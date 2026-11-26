def split_masks(masks):
    return np.asarray(
        [(mask & ((1 << 64) - 1), mask >> 64) for mask in masks],
        dtype=np.uint64,
    )


class FleetSamples(Belief):
    """Sample non-overlapping fleets from the filtered per-ship proposal."""

    def __init__(self, size):
        super().__init__(size)
        self.rng = np.random.default_rng(random.getstate()[1][1])
        self.masks = {
            length: split_masks(entry[4] for entry in geometry.entries)
            for length, geometry in self.geom.items()
        }

    def sample_fleets(self, count):
        # Oversampling followed by rejection is an importance sampler for the
        # product proposal conditioned on fleet non-overlap.
        models = self.rng.choice(len(self.q), count, p=self.model_weight)
        if self.hit_time:
            weights = np.array([state[0] for state in self.partitions])
            if not weights.size:
                return None
            selected = self.rng.choice(len(weights), count, p=weights / weights.sum())
            occupied = (
                split_masks(state[1] for state in self.partitions)[selected]
                | split_masks([int(self.sunk_mask)])
            )
        else:
            selected = None
            occupied = np.repeat(split_masks([int(self.sunk_mask)]), count, axis=0)

        valid = np.ones(count, dtype=bool)
        slots = []
        for length in sorted(self.counts, reverse=True):
            copies = self.counts[length]
            if not copies:
                continue
            if time.perf_counter() >= self.deadline:
                return None
            free_copies = copies
            if selected is not None:
                free_copies = copies - np.array(
                    [state[2].count(length) for state in self.partitions]
                )[selected]
            cumulative = self.p[length][:, :-1].cumsum(axis=1)
            indices = np.empty((copies, count), dtype=np.int16)
            rolls = self.rng.random(indices.shape)
            for model in range(len(self.q)):
                rows = models == model
                cdf = cumulative[model]
                indices[:, rows] = np.minimum(
                    np.searchsorted(
                        cdf, rolls[:, rows] * cdf[-1], side="right"
                    ),
                    cdf.size - 1,
                )
            for slot, picks in enumerate(indices):
                active = slot < free_copies
                active_array = np.broadcast_to(np.asarray(active), (count,))
                masks = self.masks[length][picks] * active_array[..., None]
                valid &= ~np.any(occupied & masks, axis=1)
                occupied |= masks
                slots.append((length, picks, active_array))

        rows = np.flatnonzero(valid)
        if rows.size < 24:
            return None
        return occupied[rows], models[rows], [
            (length, picks[rows], active[rows])
            for length, picks, active in slots
        ]

    def occupancy_rows(self, masks):
        cells = np.arange(self.n, dtype=np.uint64)
        return ((masks[:, cells // 64] >> (cells % 64)) & 1).astype(bool)

    def propagate(self, masks, models, slots):
        """Sample at most one legal move between a scan and follow-up shot."""
        own_masks, destinations, legal = [], [], []
        for length, picks, active in slots:
            own = self.masks[length][picks]
            neighbours = self.geom[length].neighbours[picks]
            in_bounds = neighbours < len(self.masks[length])
            target = self.masks[length][np.where(in_bounds, neighbours, picks[:, None])]
            free = ~np.any(target & (masks ^ own)[:, None, :], axis=2)
            own_masks.append(np.broadcast_to(own[:, None, :], target.shape))
            destinations.append(target)
            legal.append(in_bounds & free & active[:, None])
        if not legal:
            return masks
        legal_moves = np.concatenate(legal, axis=1)
        move_rank = self.rng.random(legal_moves.shape)
        choice = np.argmax(move_rank * legal_moves, axis=1)
        move_probability = 1 - (1 - self.q[models, 0]) ** len(slots)
        moved = legal_moves.any(axis=1) & (
            self.rng.random(len(masks)) < move_probability
        )
        rows = np.flatnonzero(moved)
        moved_masks = masks.copy()
        all_own = np.concatenate(own_masks, axis=1)
        all_destinations = np.concatenate(destinations, axis=1)
        moved_masks[rows] ^= all_own[rows, choice[rows]]
        moved_masks[rows] |= all_destinations[rows, choice[rows]]
        return moved_masks
