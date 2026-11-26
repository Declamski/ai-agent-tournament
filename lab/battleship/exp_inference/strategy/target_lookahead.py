class ExperimentalBelief(Belief):
    target_beam_width = 64

    def target_options(self, anchor, required_length=None, sink_at=None):
        options = super().target_options(anchor, required_length, sink_at)
        return [
            option
            for option in options
            if all(
                self.misses[cell]
                <= min(self.hit_time[hit] for hit in option[3])
                for cell in option[1]
            )
        ]

    def decision_scores(self, hunt):
        if (
            not self.partitions
            or len(self.partitions) < 2
            or time.perf_counter() >= self.deadline
        ):
            return hunt
        occupancy = np.zeros((len(self.partitions), self.n), dtype=bool)
        finishes = np.zeros_like(occupancy)
        for index, (_, _, _, plans) in enumerate(self.partitions):
            for cells in plans:
                unhit = [cell for cell in cells if not self.damage[cell]]
                occupancy[index, unhit] = True
                if len(unhit) == 1:
                    finishes[index, unhit[0]] = True
        weights = np.array([state[0] for state in self.partitions])
        weights /= weights.sum()
        target = weights @ occupancy
        live = np.flatnonzero(occupancy.any(axis=0))
        if live.size < 2:
            return hunt

        background = np.clip(
            (hunt - target) / np.maximum(1 - target, 1e-9), 0, 1
        )
        best = hunt.copy()
        for shot in live[np.argsort(hunt[live])[-12:]]:
            if time.perf_counter() >= self.deadline:
                break
            hit = occupancy[:, shot]
            miss_weight = weights * (~hit) * (1 - background[shot])
            sunk_weight = weights * finishes[:, shot]
            hit_weight = weights - sunk_weight - miss_weight
            likelihood = np.stack((miss_weight, sunk_weight, hit_weight))
            followup = likelihood @ occupancy
            followup += (
                likelihood.sum(axis=1)[:, None] - followup
            ) * background
            followup[:, self.damage] = 0.0
            followup[:, shot] = 0.0
            prior = hunt.copy()
            prior[self.damage] = 0.0
            prior[shot] = 0.0
            information_gain = followup.max(axis=1).sum() - prior.max()
            best[shot] += 0.75 * max(0.0, information_gain)
        return best
