"""Battleship agent. Team: our_team

Offence: belief filter over enemy ship placements with an explicit transition model,
run under several movement-rate hypotheses (q) and two placement priors (uniform, and
an edge-heavy one for rivals that hug the border), all Bayes-weighted by how well each
predicted our observed shot results. Sonar is used only when the hunt map is flat.
Defence: anti-density placement (lowest standard density exposure of 48 sampled
legal fleets). Until first damage, step toward cells that a miss-trusting density
shooter has probably already fired at (swept_move); after damage, move the ship
that most reduces risk around recent enemy hits.

Selected by the experiments in lab/battleship (results/battleship/lab/REPORT.md and
results/battleship/exp_defence/REPORT.md). Strategy code is generated from
lab/battleship/exp_defence/recommended.py; the required algorithms follow it.
Full rules: games/battleship/README.md
"""

from functools import lru_cache
import math
import random
import time

DIRECTIONS = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}


@lru_cache(maxsize=None)
def locations(size, length):
    result = []
    for orientation in ("H", "V"):
        for row in range(size - (length - 1 if orientation == "V" else 0)):
            for col in range(size - (length - 1 if orientation == "H" else 0)):
                cells = tuple(
                    (row + i * (orientation == "V")) * size + col + i * (orientation == "H")
                    for i in range(length)
                )
                result.append((row, col, orientation, cells, sum(1 << cell for cell in cells)))
    return tuple(result)


def edge_distance(cell, size):
    row, col = divmod(cell, size)
    return min(row, col, size - 1 - row, size - 1 - col)


def place(observation, profile):
    if profile == "mix":
        profile = random.choice(MIX_PLACEMENTS)
    if profile == "judge":
        return None
    size = observation["board_size"]
    fleet = observation["fleet"]
    if profile == "uniform":
        # Independent uniform ship draws conditioned on the whole fleet being legal.
        while True:
            picks = [random.choice(locations(size, ship["length"])) for ship in fleet]
            if sum(pick[4] for pick in picks).bit_count() == sum(ship["length"] for ship in fleet):
                break
    else:
        picks, occupied = [], 0
        anchor_r, anchor_c = random.choice(((2, 2), (2, 7), (7, 2), (7, 7)))
        placed_cells = []
        for ship in fleet:
            legal = [item for item in locations(size, ship["length"]) if not item[4] & occupied]
            if profile == "edge_only":
                edge = [item for item in legal if all(edge_distance(cell, size) == 0 for cell in item[3])]
                pick = random.choice(edge or legal)
            elif profile in ("edge_heavy", "center_avoiding"):
                strength = 1.3 if profile == "edge_heavy" else 0.45
                weights = [
                    math.exp(-strength * sum(edge_distance(cell, size) for cell in item[3]) / ship["length"])
                    for item in legal
                ]
                pick = random.choices(legal, weights=weights)[0]
            elif profile == "clustered":
                def distance(item):
                    return sum(abs(cell // size - anchor_r) + abs(cell % size - anchor_c) for cell in item[3])
                pick = min(random.sample(legal, min(18, len(legal))), key=distance)
            elif placed_cells:
                def gap(item):
                    return min(
                        abs(cell // size - r) + abs(cell % size - c)
                        for cell in item[3] for r, c in placed_cells
                    )
                pick = max(random.sample(legal, min(14, len(legal))), key=gap)
            else:
                pick = random.choice(legal)
            picks.append(pick)
            occupied |= pick[4]
            placed_cells.extend(divmod(cell, size) for cell in pick[3])
    return [
        {"ship": ship["ship"], "row": pick[0], "col": pick[1], "orientation": pick[2]}
        for ship, pick in zip(fleet, picks)
    ]


def move_ship(observation, profile):
    moves = observation["legal_moves"]
    if not moves or profile == "never":
        return None
    if profile == "random25":
        return random.choice(moves) if random.random() < 0.25 else None
    if profile == "always":
        return random.choice(moves)
    # Misses are hidden. Recent hits suggest where a rival is targeting, while
    # a sink makes the immediate chase less likely. Score only newly changed cells.
    size = observation["board_size"]
    by_ship = {ship["ship"]: ship for ship in observation["my_ships"]}
    received = observation["damage_received"][-7:]
    if not received:
        return random.choice(moves) if random.random() < 0.35 else None
    arrival_scores = {}

    def risk(row, col):
        cell = (row, col)
        if cell not in arrival_scores:
            risk_value = 0.07 * min(row, col, size - 1 - row, size - 1 - col)
            for hit in received:
                hr, hc = hit["cell"]
                distance = abs(row - hr) + abs(col - hc)
                age = observation["turn"] - hit["turn"]
                sink_factor = 0.25 if by_ship[hit["ship"]]["sunk"] else 1.0
                risk_value += sink_factor * (0.92 ** (age / 2)) * (0.45 ** distance)
            arrival_scores[cell] = risk_value
        return arrival_scores[cell]

    best = None
    best_gain = 0.012
    for move in moves:
        cells = by_ship[move["ship"]]["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        gain = sum(risk(r, c) - risk(r + dr, c + dc) for r, c in cells) / len(cells)
        gain += random.uniform(-0.006, 0.006)
        if gain > best_gain:
            best, best_gain = move, gain
    if best is not None:
        return best
    return random.choice(moves) if random.random() < 0.12 else None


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
        half = len(Q_VALUES) // 2
        self.model_weight = np.r_[
            np.full(half, (1 - EDGE_PRIOR_WEIGHT) / half), np.full(half, EDGE_PRIOR_WEIGHT / half)
        ]
        self.q = np.asarray(Q_VALUES)[:, None]
        self.p = {}
        for length, geom in self.geom.items():
            uniform = np.full(len(geom.entries), 1.0 / len(geom.entries))
            edge = np.exp(-EDGE_PRIOR_STRENGTH * np.array(
                [sum(edge_distance(c, size) for c in entry[3]) / length for entry in geom.entries]))
            edge /= edge.sum()
            rows = np.array([uniform] * half + [edge] * half)
            self.p[length] = np.pad(rows, ((0, 0), (0, 1)))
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
        self.seen_turn = 0  # turn number of the latest of our actions already assimilated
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
        # Normally exactly one action of ours is new. Process every unseen one in
        # order, so a turn answered outside the filter (safety fallback) or a
        # fresh state joining mid-game still records every hit and sink.
        unseen = sorted(
            (entry for entry in observation["my_shots"] + observation["my_sonar"] if entry["turn"] > self.seen_turn),
            key=lambda entry: entry["turn"],
        )
        for entry in unseen:
            if "target" in entry:
                self.observe_shot(entry, entry["turn"] == self.last_turn + 1)
            else:
                if self.regions is None:
                    self.prepare_regions()
                region = self.regions[self.index(entry["center"])]
                self.assimilate_scan(region, entry["reading"], observation["sonar_correct_probability"])
            self.seen_turn = entry["turn"]

    def observe_shot(self, shot, predicted):
        cell, turn = self.index(shot["target"]), shot["turn"]
        hit = shot["result"] != "MISS"
        # last_predictive belongs to our previous action only.
        if len(self.q) > 1 and self.last_predictive is not None and predicted:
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
        if self.counts[length] > 0:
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
                # One transition per round since our last decision: exactly one in
                # normal play, more only if turns were answered by the fallback.
                for _ in range(min(20, max(1, (turn - self.last_turn) // 2))):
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



@lru_cache(maxsize=None)
def standard_density(size, lengths):
    """Expected segment occupancy with independently uniform ship placements."""
    density = [0.0] * (size * size)
    for length in lengths:
        entries = locations(size, length)
        for _, _, _, cells, _ in entries:
            for cell in cells:
                density[cell] += 1 / len(entries)
    return density


def anti_density_placement(observation):
    size = observation["board_size"]
    fleet = observation["fleet"]
    lengths = tuple(ship["length"] for ship in fleet)
    density = standard_density(size, lengths)
    pools = [locations(size, length) for length in lengths]
    best, lowest = None, float("inf")
    for _ in range(48):
        occupied = 0
        picks = []
        for pool in pools:
            pick = random.choice(pool)
            while pick[4] & occupied:
                pick = random.choice(pool)
            picks.append(pick)
            occupied |= pick[4]
        exposure = sum(density[cell] for pick in picks for cell in pick[3])
        if exposure < lowest:
            best, lowest = picks, exposure
    return [
        {"ship": ship["ship"], "row": pick[0], "col": pick[1], "orientation": pick[2]}
        for ship, pick in zip(fleet, best)
    ]


_SWEPT = None


def _swept_map(size, lengths, horizon=90, runs=6):
    """S[t][cell]: chance a permanent-miss density shooter has fired at cell within t shots."""
    masks = []
    for length in lengths:
        entries = locations(size, length)
        mask = np.zeros((len(entries), size * size))
        for i, entry in enumerate(entries):
            mask[i, list(entry[3])] = 1.0
        masks.append(mask)
    rng = random.Random(12345)
    swept = np.zeros((horizon + 1, size * size))
    for _ in range(runs):
        shot = np.zeros(size * size)
        for t in range(1, horizon + 1):
            score = np.zeros(size * size)
            for mask in masks:
                score += ((mask @ shot) == 0) @ mask
            score[shot > 0] = -1.0
            best = np.flatnonzero(score >= score.max() - 1e-9)
            shot[int(rng.choice(list(best)))] = 1.0
            swept[t] += shot / runs
    return swept


def swept_move(observation, moves):
    """Before any damage: step toward cells already likely shot (and missed) by a density shooter."""
    global _SWEPT
    size = observation["board_size"]
    ships = {ship["ship"]: ship for ship in observation["my_ships"]}
    if _SWEPT is None:
        _SWEPT = _swept_map(size, tuple(ship["length"] for ship in ships.values()))
    enemy_actions = observation["turn"] - len(observation["my_shots"]) - len(observation["my_sonar"])
    k = max(0, min(enemy_actions, len(_SWEPT) - 5))
    safe, soon = _SWEPT[k], _SWEPT[k + 4] - _SWEPT[k]

    def value(row, col):
        return safe[row * size + col] - 2.0 * soon[row * size + col]

    best, best_gain = None, 0.02
    for move in moves:
        cells = ships[move["ship"]]["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        gain = sum(value(r + dr, c + dc) - value(r, c) for r, c in cells) / len(cells)
        gain += random.uniform(-0.01, 0.01)
        if gain > best_gain:
            best, best_gain = move, gain
    return best if best is not None else random.choice(moves)


def experiment_move(observation, policy):
    moves = observation["legal_moves"]
    if not moves:
        return None
    turn = observation["turn"]
    if policy == "inward" and turn >= 24:
        return random.choice(moves)

    size = observation["board_size"]
    ships = {ship["ship"]: ship for ship in observation["my_ships"]}
    density = standard_density(size, tuple(ship["length"] for ship in ships.values()))
    received = observation["damage_received"][-7:]
    if policy == "damage_away" and not received:
        return swept_move(observation, moves)

    @lru_cache(maxsize=None)
    def damage_risk(row, col):
        return sum(
            (0.25 if ships[hit["ship"]]["sunk"] else 1.0)
            * 0.92 ** ((turn - hit["turn"]) / 2)
            * 0.45 ** (abs(row - hit["cell"][0]) + abs(col - hit["cell"][1]))
            for hit in received
        )

    def hunt_risk(row, col):
        depth = edge_distance(row * size + col, size)
        # Average a centre-weighted density prior and a perimeter-biased sweep.
        # A swept perimeter is likely stale later, especially if our hits came
        # from there early. The agent never sees the rival's actual misses.
        opening = max(0, 1 - turn / 80)
        return density[row * size + col] + opening * 0.23 * 0.45 ** depth + 0.5 * damage_risk(row, col)

    def move_score(move):
        ship = ships[move["ship"]]
        cells = ship["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        if policy in ("inward", "keep_edge"):
            delta = sum(
                edge_distance((row + dr) * size + col + dc, size) - edge_distance(row * size + col, size)
                for row, col in cells
            ) / len(cells)
            return (delta if policy == "inward" else -delta) + random.uniform(-0.3, 0.3)
        if policy == "nonadjacent":
            others = {tuple(cell) for name, other in ships.items() if name != move["ship"] for cell in other["cells"]}
            contacts = sum(
                (row + dr + nr, col + dc + nc) in others
                for row, col in cells for nr, nc in DIRECTIONS.values()
            )
            old_contacts = sum(
                (row + nr, col + nc) in others
                for row, col in cells for nr, nc in DIRECTIONS.values()
            )
            return old_contacts - contacts + random.random()
        risk = damage_risk if policy == "damage_away" else hunt_risk
        before = sum(risk(row, col) for row, col in cells) / len(cells)
        after = sum(risk(row + dr, col + dc) for row, col in cells) / len(cells)
        if policy == "hunt_risk":
            # The ship with the highest estimated per-cell exposure moves first.
            return (before, -after, random.random())
        return before - after + random.uniform(-0.02, 0.02)

    return max(moves, key=move_score)


def start_defence(observation):
    if DEFENCE_MIX:
        placement, movement = random.choices(DEFENCE_MIX, weights=DEFENCE_WEIGHTS)[0]
    else:
        placement, movement = PLACEMENT, MOVEMENT
    placements = anti_density_placement(observation) if placement == "anti_density" else place(observation, placement)
    return placements, movement



_STATE = None
_MOVEMENT = None


def _strategy_act(observation):
    global _STATE, _MOVEMENT
    if observation["phase"] == "placement":
        _STATE = None
        random.randrange(2)  # Match the champion's RNG use before placement.
        placements, _MOVEMENT = start_defence(observation)
        return {"placements": placements}

    if _MOVEMENT in ("always", "evasive"):
        movement = move_ship(observation, _MOVEMENT)
    else:
        movement = experiment_move(observation, _MOVEMENT)
    if OFFENCE == "probe":
        action = {"shot": [0, 0]}
    else:
        if _STATE is None:
            _STATE = Belief(observation["board_size"])
        action = _STATE.action(observation)
    if movement is not None:
        action["move"] = movement
    return action


OFFENCE = 'filter'
PLACEMENT = 'anti_density'
MOVEMENT = 'damage_away'
DEFENCE_MIX = ()
DEFENCE_WEIGHTS = ()
Q_VALUES = (0.0, 0.1, 0.3, 0.6, 1.0) * 2
# Models 0-4 use a uniform placement prior and models 5-9 an edge-heavy one (cells weighted
# exp(-strength * mean edge distance)); the edge models start with 20% of the weight.
EDGE_PRIOR_STRENGTH = 1.5
EDGE_PRIOR_WEIGHT = 0.2
SONAR = 'flat'
EDGE_BIAS = 0.0


# ---------------------------------------------------------------------------------
# Required algorithms. check_requirements() tests these.
# ---------------------------------------------------------------------------------


_DIRECTIONS = ((-1, 0), (1, 0), (0, 1), (0, -1))


def _start_limits(length, board_size, orientation):
    """Largest legal row and column for the ship's top-left cell."""
    if orientation == "H":
        return board_size - 1, board_size - length
    return board_size - length, board_size - 1


def _covered_cells(row, col, orientation, length):
    if orientation == "H":
        return ((row, col + offset) for offset in range(length))
    return ((row + offset, col) for offset in range(length))


@lru_cache(maxsize=64)
def placements_for_length(length, board_size=10):
    """Cache all (row, col, orientation, cells, mask) tuples for a ship length.

    Cells are (row, col) tuples. The mask uses bit row * board_size + col
    for each covered cell, so intersections can be tested with bitwise AND.
    """
    placements = []
    for row, col, orientation in consistent_placements(length, board_size, (), ()):
        cells = tuple(_covered_cells(row, col, orientation, length))
        mask = sum(1 << (r * board_size + c) for r, c in cells)
        placements.append((row, col, orientation, cells, mask))
    return tuple(placements)


def consistent_placements(length, board_size, blocked, required):
    """Every position of one ship consistent with the evidence.

    blocked   cells the ship cannot occupy, as [[row, col], ...]
    required  cells the ship must cover, as [[row, col], ...]

    Returns [[row, col, "H" or "V"], ...], where [row, col] is the ship's top-left cell,
    in any order and without duplicates. Length is always at least 2.
    """
    blocked = set(map(tuple, blocked))
    required = set(map(tuple, required))
    if length > board_size or len(required) > length or blocked & required:
        return []

    if required:
        rows, cols = zip(*required)
        top, bottom = min(rows), max(rows)
        left, right = min(cols), max(cols)
        if top < 0 or left < 0 or bottom >= board_size or right >= board_size:
            return []
        if top != bottom and left != right:
            return []

    placements = []
    for orientation in "HV":
        last_row, last_col = _start_limits(length, board_size, orientation)
        first_row = first_col = 0
        if required:
            # A start must be at or before the first required cell, and its
            # far end must reach the last one on each axis.
            row_span = length - 1 if orientation == "V" else 0
            col_span = length - 1 if orientation == "H" else 0
            first_row = max(0, bottom - row_span)
            first_col = max(0, right - col_span)
            last_row = min(last_row, top)
            last_col = min(last_col, left)

        for row in range(first_row, last_row + 1):
            for col in range(first_col, last_col + 1):
                if blocked and not blocked.isdisjoint(_covered_cells(row, col, orientation, length)):
                    continue
                placements.append([row, col, orientation])
    return placements


def sonar_likelihood(true_count, reading, region_cells, p):
    """Probability of a reading under the judge's clipped sonar model."""
    if not (0 <= reading <= region_cells and 0 <= true_count <= region_cells):
        return 0.0
    distance = abs(reading - true_count)
    if distance > 1:
        return 0.0

    error = (1 - p) / 2
    valid_neighbors = (true_count > 0) + (true_count < region_cells)
    total = p + valid_neighbors * error
    if total == 0:
        return 0.0
    return (p if distance == 0 else error) / total


def sonar_posterior(prior, reading, region_cells, correct_probability):
    """Bayes' rule: P(true count | sonar reading).

    prior  {"0": 0.5, "1": 0.3, ...}, a probability for each true count (keys are strings,
           and never above region_cells)
    reading  the number the sonar returned
    region_cells  how many cells the sonar covered, which is the largest possible reading

    Sensor model: the reading equals the true count with correct_probability, and is
    one lower or one higher with the remaining probability split equally. A reading
    outside 0..region_cells is impossible, so the other outcomes are renormalised.

    Returns {"0": p0, "1": p1, ...}, the posterior over the same keys.
    If the reading has zero evidence under the prior, returns a copy of the prior.
    """
    joint = {
        count: mass * sonar_likelihood(int(count), reading, region_cells, correct_probability)
        for count, mass in prior.items()
    }
    evidence = sum(joint.values())
    if evidence == 0:
        return dict(prior)
    return {count: mass / evidence for count, mass in joint.items()}


def predict_ship_belief(belief, length, orientation, move_probability):
    """One prediction step of a belief filter for one unseen ship.

    belief[row][col] = P(the ship's top-left cell is [row, col]), on a square board.

    Transition model used here: with move_probability the ship moves one cell, chosen
    uniformly among the directions where it stays on the board. Otherwise it stays
    put. A ship with no legal direction always stays put.

    Returns the new belief, with the same shape.
    Any input mass at an invalid start is left in place to conserve total mass.
    Legal starts only send mass to legal starts.
    """
    board_size = len(belief)
    last_row, last_col = _start_limits(length, board_size, orientation)
    predicted = [[0.0] * board_size for _ in belief]
    for row, belief_row in enumerate(belief):
        for col, mass in enumerate(belief_row):
            if mass == 0:
                continue
            if row > last_row or col > last_col:
                predicted[row][col] += mass
                continue

            neighbors = [
                (row + dr, col + dc)
                for dr, dc in _DIRECTIONS
                if 0 <= row + dr <= last_row and 0 <= col + dc <= last_col
            ]
            if not neighbors:
                predicted[row][col] += mass
                continue

            predicted[row][col] += mass * (1 - move_probability)
            moved_mass = mass * move_probability / len(neighbors)
            for next_row, next_col in neighbors:
                predicted[next_row][next_col] += moved_mass
    return predicted


# ---------------------------------------------------------------------------------
# Safety layer. An exception, an illegal action or running out of clock loses the
# game, so every answer is checked, and a cheap legal fallback takes over on error
# or when the clock runs low. In tests the full strategy uses under 0.1 s per game
# (0.3 s on a quarter of a CPU), so the fallback should never be needed.
# ---------------------------------------------------------------------------------

CLOCK_RESERVE_S = 1.0  # below this, skip the belief filter entirely
_FALLBACK_RNG = random.Random(20261126)


def _fallback_shot(observation):
    """Hunt-and-target without probabilities: shoot next to an unsunk hit, else a random cell."""
    size = observation["board_size"]
    damaged = {tuple(s["target"]) for s in observation["my_shots"] if s["result"] in ("HIT", "SUNK")}
    hits = [tuple(s["target"]) for s in observation["my_shots"] if s["result"] == "HIT"]
    near = sorted({
        (r + dr, c + dc)
        for r, c in hits
        for dr, dc in _DIRECTIONS
        if 0 <= r + dr < size and 0 <= c + dc < size and (r + dr, c + dc) not in damaged
    })
    if near:
        return list(_FALLBACK_RNG.choice(near))
    free = [(r, c) for r in range(size) for c in range(size) if (r, c) not in damaged and (r + c) % 2 == 0]
    free = free or [(r, c) for r in range(size) for c in range(size) if (r, c) not in damaged]
    return list(_FALLBACK_RNG.choice(free))


def _in_board(cell, size):
    return (
        isinstance(cell, (list, tuple)) and len(cell) == 2
        and all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < size for v in cell)
    )


def _checked_turn(action, observation):
    """Return a legal copy of the strategy's answer, or None if it cannot be repaired."""
    if not isinstance(action, dict):
        return None
    size = observation["board_size"]
    answer = {}
    if "sonar" in action and action["sonar"] is not None:
        cell = [int(v) for v in action["sonar"]]
        if observation.get("sonar_remaining", 0) <= 0 or not _in_board(cell, size):
            return None
        answer["sonar"] = cell
    else:
        cell = action.get("shot")
        if cell is None:
            return None
        cell = [int(v) for v in cell]
        if not _in_board(cell, size):
            return None
        answer["shot"] = cell
    move = action.get("move")
    if move is not None:
        legal = {(m["ship"], m["direction"]) for m in observation.get("legal_moves") or []}
        if isinstance(move, dict) and (move.get("ship"), move.get("direction")) in legal:
            answer["move"] = {"ship": move["ship"], "direction": move["direction"]}
    return answer


def _valid_placements(placements, observation):
    """Each fleet ship exactly once, on the board, straight, and not overlapping."""
    if placements is None:
        return True
    size = observation["board_size"]
    lengths = {ship["ship"]: ship["length"] for ship in observation["fleet"]}
    if sorted(p["ship"] for p in placements) != sorted(lengths):
        return False
    used = set()
    for p in placements:
        if p["orientation"] not in ("H", "V"):
            return False
        cells = tuple(_covered_cells(int(p["row"]), int(p["col"]), p["orientation"], lengths[p["ship"]]))
        if any(not (0 <= r < size and 0 <= c < size) for r, c in cells) or used & set(cells):
            return False
        used |= set(cells)
    return True


def act(observation):
    """Judge entry point: the full strategy, guarded by validation and a time reserve."""
    if observation["phase"] == "placement":
        try:
            answer = _strategy_act(observation)
            if _valid_placements(answer.get("placements"), observation):
                return answer
        except Exception:
            pass
        return {"placements": None}  # the judge places the fleet at random

    remaining = observation.get("time_remaining_s")
    if remaining is not None and remaining < CLOCK_RESERVE_S:
        return {"shot": _fallback_shot(observation)}
    try:
        answer = _checked_turn(_strategy_act(observation), observation)
    except Exception:
        answer = None
    return answer if answer is not None else {"shot": _fallback_shot(observation)}
