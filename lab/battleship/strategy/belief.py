"""Placement density and the moving-fleet belief filter."""

from collections import Counter
import numpy as np


class Geometry:
    def __init__(self, size, length):
        entries = locations(size, length)
        self.entries = entries
        self.cells = np.array([entry[3] for entry in entries], dtype=np.int16)
        indices = {entry[:3]: i for i, entry in enumerate(entries)}
        neighbours = [
            [indices.get((r + dr, c + dc, axis), len(entries)) for dr, dc in DIRECTIONS.values()]
            for r, c, axis, _, _ in entries
        ]
        self.neighbours = np.asarray(neighbours, dtype=np.int16)
        covering = [[] for _ in range(size * size)]
        for p, cells in enumerate(self.cells.tolist()):
            for cell in cells:
                covering[cell].append(p)
        self.covering = covering
        width = max(map(len, covering))
        self.by_cell = np.array(
            [items + [len(entries)] * (width - len(items)) for items in covering],
            dtype=np.int16,
        )

    def occupancy(self, weights):
        return weights[:, self.by_cell].sum(axis=2)


class Belief:
    def __init__(self, size):
        self.size = size
        self.n = size * size
        self.counts = Counter({2: 1, 3: 2, 4: 1, 5: 1})
        self.geom = {length: Geometry(size, length) for length in self.counts}
        self.model_weight = np.full(len(Q_VALUES), 1.0 / len(Q_VALUES))
        self.q = np.asarray(Q_VALUES)[:, None]
        self.p = {
            length: np.pad(np.full((len(self.q), len(geom.entries)), 1.0 / len(geom.entries)), ((0, 0), (0, 1)))
            for length, geom in self.geom.items()
        }
        self.legal = {}
        self.inbound = {}
        self.degree = {}
        self.misses = np.full(self.n, -1000)
        self.damage = np.zeros(self.n, dtype=bool)
        self.hit_time = {}
        self.first_hit_prior = {}
        self.sunk_cells = set()
        self.sunk_mask = 0
        self.prior = {}
        self.last_predictive = None
        self.last_turn = 0
        self.sonar_centers = []
        self.regions = None
        self.edge = np.array([edge_distance(cell, size) for cell in range(self.n)])
        self.opening_bias = random.choice((0.0, 0.20, 0.55)) if EDGE_BIAS is None else EDGE_BIAS
        self.refresh_legality()

    def index(self, cell):
        return cell[0] * self.size + cell[1]

    def refresh_legality(self):
        for length, geom in self.geom.items():
            legal = np.r_[~self.damage[geom.cells].any(axis=1), False]
            self.legal[length] = legal
            neighbours = geom.neighbours
            inbound = np.where(legal[neighbours], neighbours, len(geom.entries))
            self.inbound[length] = inbound
            self.degree[length] = (inbound != len(geom.entries)).sum(axis=1)

    def normalise(self, length, weights, excluded=()):
        totals = weights.sum(axis=1)
        if np.any(totals <= 1e-15):
            usable = self.legal[length].copy()
            usable[list(excluded)] = False
            if usable.any():
                weights[totals <= 1e-15] = usable / usable.sum()
            totals = weights.sum(axis=1)
        weights /= np.maximum(totals[:, None], 1e-15)

    def observe(self, observation):
        latest_shot = observation["my_shots"][-1:]
        if latest_shot and latest_shot[0]["turn"] > self.last_turn:
            shot = latest_shot[0]
            cell, turn = self.index(shot["target"]), shot["turn"]
            hit = shot["result"] != "MISS"
            if len(self.q) > 1 and self.last_predictive is not None:
                full = self.last_predictive if hit else 1 - self.last_predictive
                updated = self.model_weight * np.clip(full, 0.002, 0.998)
                self.model_weight = 0.995 * updated / updated.sum() + 0.005 / len(self.q)
            if hit:
                self.damage[cell] = True
                self.hit_time[cell] = turn
                self.first_hit_prior[cell] = self.prior
                self.refresh_legality()
                if shot["result"] == "SUNK":
                    self.resolve_sink(cell, shot["sunk_length"])
            elif not shot.get("already_damaged"):
                self.misses[cell] = turn
            if OFFENCE == "filter" and (hit or not shot.get("already_damaged")):
                for length, geom in self.geom.items():
                    if self.counts[length]:
                        self.p[length][:, geom.covering[cell]] = 0.0
                        self.normalise(length, self.p[length], geom.covering[cell])

        latest_scan = observation["my_sonar"][-1:]
        if latest_scan and latest_scan[0]["turn"] > self.last_turn:
            scan = latest_scan[0]
            region = self.regions[self.index(scan["center"])]
            self.assimilate_scan(region, scan["reading"], observation["sonar_correct_probability"])

    def predict(self):
        for length, geom in self.geom.items():
            if not self.counts[length]:
                continue
            weights = self.p[length]
            degree = self.degree[length]
            leaving = np.zeros_like(weights)
            leaving[:, :-1] = weights[:, :-1] / np.maximum(degree, 1)
            incoming = leaving[:, self.inbound[length]].sum(axis=2)
            weights[:, :-1] += self.q * (incoming - weights[:, :-1] * (degree > 0))
            weights[:, ~self.legal[length]] = 0.0

    def density(self, turn):
        if OFFENCE == "static":
            cell_weight = (self.misses < 0).astype(float)
        else:
            # Retention recovers half of the excluded probability about every
            # nine of our turns. A new miss still eliminates that placement.
            age = np.maximum(0, (turn - self.misses - 1) / 2)
            cell_weight = 1.0 - np.exp2(-age / 9.0)
        for length, geom in self.geom.items():
            if self.counts[length]:
                weights = self.p[length]
                weights[0, :-1] = cell_weight[geom.cells].prod(axis=1)
                weights[:, ~self.legal[length]] = 0.0
                # A static model stays empty when its permanent constraints conflict.
                if weights.sum() > 0:
                    weights /= weights.sum()

    def target_options(self, anchor, required_length=None, sink_at=None):
        options = []
        for length, geom in self.geom.items():
            if not self.counts[length] or (required_length is not None and length != required_length):
                continue
            for p in geom.covering[anchor]:
                cells = geom.entries[p][3]
                mask = geom.entries[p][4]
                if mask & self.sunk_mask:
                    continue
                hits = tuple(cell for cell in cells if cell in self.hit_time)
                earliest = min(hits, key=self.hit_time.get)
                when = self.hit_time[earliest]
                if sink_at is None:
                    if len(hits) == length:
                        continue
                    if any(
                        self.misses[cell] >= 0 if OFFENCE == "static" else self.misses[cell] > when
                        for cell in cells if cell not in self.hit_time
                    ):
                        continue
                elif len(hits) != length:
                    continue
                prior = self.first_hit_prior[earliest].get(length)
                likelihood = float(prior[p]) if prior is not None else 0.0
                options.append((length, cells, mask, hits, max(likelihood, 1e-9)))
        return options

    def resolve_sink(self, last_hit, length):
        candidates = self.target_options(last_hit, length, sink_at=last_hit)
        if candidates:
            def explanation(candidate):
                _, cells, _, _, likelihood = candidate
                others = set(self.hit_time) - set(cells)
                compatible = sum(
                    any(not option[2] & candidate[2] for option in self.target_options(hit))
                    for hit in others
                )
                return compatible, likelihood

            _, cells, mask, _, _ = max(candidates, key=explanation)
            self.sunk_cells.update(cells)
            self.sunk_mask |= mask
            for cell in cells:
                self.hit_time.pop(cell, None)
                self.first_hit_prior.pop(cell, None)
        self.counts[length] -= 1

    def target_map(self):
        target = np.zeros(self.n)
        damaged_counts = Counter()
        if not self.hit_time:
            return target, damaged_counts
        candidates = {cell: self.target_options(cell) for cell in self.hit_time}
        ordered = sorted(candidates, key=lambda cell: len(candidates[cell]))
        # Keep multiple partitions, including adjacent hits on different ships.
        # Each hypothesis contains frozen, non-overlapping placements.
        beam = [(1.0, 0, (), ())]
        for cell in ordered:
            bit = 1 << cell
            grown = []
            for prob, occupied, used, plans in beam:
                if occupied & bit:
                    grown.append((prob, occupied, used, plans))
                    continue
                for length, cells, mask, hits, likelihood in candidates[cell]:
                    available = self.counts[length] - used.count(length)
                    if available > 0 and not occupied & mask:
                        grown.append((prob * likelihood * available, occupied | mask, (*used, length), (*plans, cells)))
            if not grown:
                continue
            grown.sort(key=lambda state: state[0], reverse=True)
            beam = grown[:24]
        total = sum(item[0] for item in beam)
        for weight, _, used, plans in beam:
            prob = weight / total
            for length, cells in zip(used, plans):
                damaged_counts[length] += prob
                for cell in cells:
                    if not self.damage[cell]:
                        target[cell] += prob
        return target, damaged_counts

    def prepare_regions(self):
        self.regions = [
            {
                rr * self.size + cc
                for rr in range(max(0, row - 1), min(self.size, row + 2))
                for cc in range(max(0, col - 1), min(self.size, col + 2))
            }
            for row, col in map(lambda cell: divmod(cell, self.size), range(self.n))
        ]

    def sonar_likelihood(self, true, reading, size, accuracy):
        error = (1.0 - accuracy) / 2
        mass = accuracy + error * ((true > 0).astype(int) + (true < size).astype(int))
        return np.where(true == reading, accuracy, np.where(abs(true - reading) == 1, error, 0.0)) / mass

    def scan_components(self, region, model_weights):
        counts, histograms, lengths = {}, {}, []
        for length, geom in self.geom.items():
            if self.counts[length]:
                region_mask = np.zeros(self.n, dtype=bool)
                region_mask[list(region)] = True
                count = region_mask[geom.cells].sum(axis=1)
                counts[length] = count
                histograms[length] = np.bincount(count, weights=model_weights[length][:-1], minlength=length + 1)
                lengths.extend([length] * self.counts[length])
        return counts, histograms, lengths

    def count_distribution(self, histograms, lengths):
        distribution = np.ones(1)
        for length in lengths:
            distribution = np.convolve(distribution, histograms[length])
        return distribution

    def assimilate_scan(self, region, reading, accuracy):
        # Convolve the other ships' regional count distributions. The ships
        # are independent in the free-fleet approximation, with known sunk
        # segments added deterministically. We only scan with no active target.
        known = len(self.sunk_cells & region)
        evidence = []
        for model in range(len(self.q)):
            weights = {length: p[model] for length, p in self.p.items()}
            counts, histograms, lengths = self.scan_components(region, weights)
            likelihoods = {}
            for length in counts:
                other_lengths = lengths.copy()
                other_lengths.remove(length)
                other_count = self.count_distribution(histograms, other_lengths)
                true = np.minimum(known + counts[length][:, None] + np.arange(other_count.size), len(region))
                likelihoods[length] = self.sonar_likelihood(true, reading, len(region), accuracy) @ other_count
            evidence.append(next(
                (float(np.dot(like, weights[length][:-1])) for length, like in likelihoods.items()), 1.0
            ))
            for length, likelihood in likelihoods.items():
                weights[length][:-1] *= likelihood
        for length in counts:
            self.normalise(length, self.p[length])
        posterior = self.model_weight * np.maximum(evidence, 0.002)
        self.model_weight = 0.995 * posterior / posterior.sum() + 0.005 / len(self.q)

    def scan_center(self, hunt, observation):
        if self.regions is None:
            self.prepare_regions()
        accuracy = observation["sonar_correct_probability"]
        # Screen centres by nearby occupancy, then rank a small candidate set
        # by expected information about the true 3×3 count.
        proposals = sorted(range(self.n), key=lambda cell: sum(hunt[point] for point in self.regions[cell]), reverse=True)
        best = None
        best_info = -1.0
        for cell in proposals[:16]:
            region = self.regions[cell]
            if any(len(region & self.regions[prior]) > 3 for prior in self.sonar_centers):
                continue
            _, histograms, lengths = self.scan_components(region, self.prior)
            count = self.count_distribution(histograms, lengths)
            true = np.minimum(len(self.sunk_cells & region) + np.arange(count.size), len(region))
            sensor = np.array([self.sonar_likelihood(true, r, len(region), accuracy) for r in range(len(region) + 1)])
            reading = sensor @ count
            entropy = -np.sum(reading * np.log(np.maximum(reading, 1e-15)))
            noise = -(sensor * np.log(np.maximum(sensor, 1e-15))).sum(axis=0) @ count
            if entropy - noise > best_info:
                best_info, best = entropy - noise, cell
        return best

    def hunt_scores(self, hunt, target):
        return hunt.copy()

    def action(self, observation):
        turn = observation["turn"]
        self.observe(observation)
        if OFFENCE == "filter":
            if turn > 0:
                self.predict()
        else:
            self.density(turn)
        self.prior = {length: self.model_weight @ weights for length, weights in self.p.items() if self.counts[length]}
        target, damaged = self.target_map()
        empty = np.ones((len(self.q), self.n))
        for length, geom in self.geom.items():
            unhit = max(0.0, self.counts[length] - damaged[length])
            if unhit:
                occupancy = geom.occupancy(self.p[length])
                empty *= np.maximum(0, 1 - occupancy) ** unhit
        hunt_models = 1 - (1 - target) * empty
        hunt = self.model_weight @ hunt_models
        if self.opening_bias:
            # Edge preference is strongest before the first discovery.
            hunt *= 1.0 + self.opening_bias * np.exp(-self.edge) / (1.0 + len(self.sunk_cells) / 5)

        action = None
        play_number = turn // 2
        if SONAR != "never" and observation["sonar_remaining"] and not self.hit_time:
            live = hunt[~self.damage]
            if SONAR == "early":
                should_scan = (play_number in (0, 4)) or (play_number < 9 and len(self.sonar_centers) < 2 and play_number >= 4)
            else:
                should_scan = play_number >= 12 and live.max() < 0.30 and live.max() < 2.25 * live.mean()
            if should_scan:
                center = self.scan_center(hunt, observation)
                if center is not None:
                    action = {"sonar": list(divmod(center, self.size))}
                    self.sonar_centers.append(center)
                    self.last_predictive = None
        if action is None:
            # Hunt and frozen-target probabilities share the same cell score.
            score = self.hunt_scores(hunt, target)
            score[self.damage] = -1.0
            if OFFENCE == "static":
                score[self.misses >= 0] = -1.0
            if score.max() <= 0:
                options = np.flatnonzero((self.misses < 0) & ~self.damage)
                # A fixed q=0 filter can recover from a wrong static assumption.
                if not options.size and OFFENCE != "static":
                    options = np.flatnonzero(~self.damage)
                cell = int(random.choice(options)) if options.size else (min(self.hit_time or self.sunk_cells, default=0))
            else:
                # Apply the deterministic model score with only a tiny tie-break.
                best = np.flatnonzero(score >= score.max() - 1e-12)
                cell = int(random.choice(best))
            self.last_predictive = hunt_models[:, cell]
            action = {"shot": list(divmod(cell, self.size))}
        self.last_turn = turn
        return action
