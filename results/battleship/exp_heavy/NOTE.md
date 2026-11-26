# More compute for the same filter

`lab/battleship/exp_heavy/heavy.py` = team agent with 9 movement-rate hypotheses instead of 5
(0, .03, .07, .12, .2, .3, .45, .65, 1) and a hit-assignment beam of 96 instead of 24.

Head-to-head vs the team agent, 1,200 games, seeds 995000+: heavy 47.8% [44.9, 50.6], team 52.2%.
Mean turns to sink: 60.0 vs 59.7. Decision time p95 0.057 s vs 0.053 s per game.

Not adopted. Together with the inference experiment (joint-fleet sampling, VOI sonar, lookahead
targeting all tied), this indicates compute is not the bottleneck: our offence is limited by the
model (independent ships, uniform moves), not by search width.
