"""Additional hunt policies for the defence experiment's standalone agents."""


class PriorityBelief(Belief):
    """Finish a pinned ship, sweep the opening region, then use the filter."""

    def hunt_scores(self, hunt, target):
        if target.max() > 0:
            return target.copy()
        region = self.edge == 0 if HUNT_REGION == "perimeter" else self.edge >= 2
        untried = region & (self.misses < 0) & ~self.damage
        return np.where(untried, hunt + 1e-6, -1.0) if untried.any() else hunt.copy()


class InwardBelief(Belief):
    """Start with an edge prior and favour inward moves for the first 12 turns."""

    def __init__(self, size):
        super().__init__(size)
        self.direction_weights = {}
        self.inbound_weights = {}
        for length, geom in self.geom.items():
            depth = self.edge[geom.cells].mean(axis=1)
            on_perimeter = (self.edge[geom.cells] == 0).all(axis=1)
            self.p[length][:, :-1] *= 0.25
            self.p[length][:, :-1] += 0.75 * on_perimeter / on_perimeter.sum()
            delta = np.r_[depth, 0][geom.neighbours] - depth[:, None]
            outgoing = np.pad(np.exp(1.6 * np.sign(delta)), ((0, 1), (0, 0)))
            self.direction_weights[length] = outgoing
            self.inbound_weights[length] = outgoing[geom.neighbours, [1, 0, 3, 2]]

    def predict(self):
        if self.last_turn >= 24:
            super().predict()
            return
        for length, geom in self.geom.items():
            if not self.counts[length]:
                continue
            weights = self.p[length]
            inbound = self.inbound[length]
            degree = (self.direction_weights[length][:-1] * (inbound != len(geom.entries))).sum(axis=1)
            leaving = np.zeros_like(weights)
            leaving[:, :-1] = weights[:, :-1] / np.where(degree > 0, degree, 1.0)
            incoming = (leaving[:, inbound] * self.inbound_weights[length]).sum(axis=2)
            weights[:, :-1] += self.q * (incoming - weights[:, :-1] * (degree > 0))
            weights[:, ~self.legal[length]] = 0.0
