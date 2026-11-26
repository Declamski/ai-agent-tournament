class ExperimentalBelief(FleetSamples):
    followup_weights = np.array([1.0, 0.8, 0.64])

    def decision_scores(self, hunt):
        if time.perf_counter() + 0.00055 >= self.deadline:
            return hunt
        samples = self.sample_fleets(384)
        if samples is None or time.perf_counter() + 0.0002 >= self.deadline:
            return hunt
        masks, _, _ = samples
        occupancy = self.occupancy_rows(masks)
        occupancy[:, self.damage] = False
        joint = occupancy.mean(axis=0)
        influence = 0.85 * len(masks) / (len(masks) + 160)
        return (1 - influence) * hunt + influence * joint

    def followup_value(self, occupancy):
        top = np.sort(occupancy[..., ~self.damage], axis=-1)[..., -3:][..., ::-1]
        return top @ self.followup_weights

    def choose_scan(self, hunt, observation):
        live = hunt[~self.damage]
        if (
            observation["turn"] // 2 < 12
            or live.max() >= 0.30
            or live.max() >= 2.25 * live.mean()
            or time.perf_counter() + 0.0012 >= self.deadline
        ):
            return None
        if self.regions is None:
            self.prepare_regions()
        samples = self.sample_fleets(320)
        if samples is None or time.perf_counter() + 0.00065 >= self.deadline:
            return None
        masks, models, slots = samples
        current = self.occupancy_rows(masks)
        future = self.occupancy_rows(self.propagate(masks, models, slots)).astype(float)
        shot = int(np.argmax(np.where(self.damage, -1, hunt)))
        hits = current[:, shot]
        shoot_future = future.copy()
        shoot_future[hits] = current[hits]
        shoot_future[:, shot] = 0
        shoot_value = float(
            hits.sum()
            + self.followup_value(shoot_future[hits].sum(axis=0))
            + self.followup_value(shoot_future[~hits].sum(axis=0))
        )
        accuracy = observation["sonar_correct_probability"]
        ranked = sorted(
            range(self.n),
            key=lambda cell: hunt[list(self.regions[cell])].sum(),
            reverse=True,
        )
        best = None
        for center in ranked[:12]:
            if time.perf_counter() + 0.00015 >= self.deadline:
                break
            region = self.regions[center]
            if any(
                len(region & self.regions[prior]) > 3
                for prior in self.sonar_centers
            ):
                continue
            true = current[:, list(region)].sum(axis=1)
            readings = np.arange(len(region) + 1)
            sensor = self.sonar_likelihood(
                true[None, :], readings[:, None], len(region), accuracy
            )
            weighted = np.einsum("rs,sc->rc", sensor, future)
            value = float(self.followup_value(weighted).sum())
            if value > shoot_value:
                best, shoot_value = center, value
        return best
