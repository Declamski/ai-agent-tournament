# Independent verification of the adaptive edge prior (refine C)

New = team agent after merge 64b6178. Prev = team agent at 6be6241 (`prev_agent.py`). Fresh seeds.

- Head-to-head, 2,000 games (seeds 2,100,000+): new 56.9% [54.7, 59.0]. Significant.
- 600 games per opponent (seeds 2,200,000+), 13 opponents: mean 91.8% vs 89.1%; worst 79.2% (cm5) vs 69.5% (cm7).
  Gains: edge_counter +23.7, cm7 edge fleet +16.7. Small dips: cm5 -4.0, cm1 -2.2, demo_a -2.2.
  cm5 across all blocks run (400 + 1,600 + 600 games): weighted change about -0.7 points, i.e. noise.
