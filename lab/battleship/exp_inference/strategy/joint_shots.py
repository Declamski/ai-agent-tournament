class ExperimentalBelief(FleetSamples):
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
        # Shrink noisy accepted samples towards the champion's estimate.
        influence = 0.85 * len(masks) / (len(masks) + 160)
        return (1 - influence) * hunt + influence * joint
