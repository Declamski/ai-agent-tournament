# our_team technical explanation

## Battleship

File: `battleship_agent.py`. Evidence: `results/battleship/` (lab report, defence and inference experiments, final check, Colab emulation).

### Problem formulation

- **State (hidden):** the position of each enemy ship, as a top-left cell and an orientation, and which of its segments are damaged. Ships move one cell per turn until their first hit, so the state changes between our observations.
- **Observations:** only the results of our own shots (`MISS`, `HIT`, `SUNK` with its length), our two noisy sonar readings, and the damage our own fleet has taken. We never see enemy moves or enemy misses.
- **Actions:** place the fleet once. Then, each turn, an optional one-cell move of one of our undamaged ships, followed by either a shot or a sonar scan.
- **Objective:** destroy all 17 enemy segments before the enemy destroys ours. If neither side finishes, the winner is decided on segments destroyed, then ships sunk. So offence means sinking quickly, and defence means making the rival's hunt slow.

### Algorithms

**Constraints over hidden positions (CSP).** Each enemy ship is a variable. Its domain is its legal placements: every top-left cell and orientation that fits on the board, precomputed with their covered cells and their neighbours one move away. The constraints are:

- a placement may not cover a cell we know is damaged unless that ship is the one that was hit;
- a hit ship's placement must cover its hits;
- ships may not overlap;
- a miss rules out every placement covering that cell, but only at the moment of the shot.

`consistent_placements` implements this for one ship. It generates only placements whose span can cover every required cell, and it rejects blocked cells early (forward checking). When a hit lands, placements of the free ships that cover the damaged cell are pruned at once (`refresh_legality`). Hits are assigned to ships by a beam search over non-overlapping hit-to-placement assignments (`target_map`, beam width 24). This keeps alternative explanations alive, so two touching ships are not mistaken for one.

**What the agent knows with certainty.** A hit ship can never move again, so its placement is frozen. A sunk report fixes that ship's length, and the footprint is resolved to the explanation most compatible with the remaining hits. Damaged cells never need a second shot.

**Transition model and belief filter (HMM-style).** For each undamaged ship length we keep a probability distribution over placements. Each turn is one step of a Bayes filter:

1. **Predict.** With probability `q` the ship moves to a uniformly chosen legal neighbouring placement; otherwise it stays (`predict`). The required `predict_ship_belief` implements the same model on a grid of top-left cells.
2. **Update.** A miss sets to zero every placement covering the shot cell, then the distribution is renormalised. Later prediction steps let probability flow back into that cell, so old misses gradually stop proving anything.

The rival's movement rate is unknown and need not be random, and so is its placement style. We run ten filters in parallel: `q` = 0, 0.1, 0.3, 0.6 and 1.0, each under two initial placement priors. One is uniform over legal placements. The other is edge-heavy (each placement weighted by `exp(-1.5 * mean edge distance of its cells)`), for rivals that hug the border. The edge models start with 20% of the weight. Each filter's weight is updated by Bayes' rule from the probability it gave to each observed shot result *before* seeing it, so hits on the perimeter move weight to the edge models, and a run of misses on border cells moves it back. A small floor keeps every hypothesis alive, so a few surprises cannot lock in a wrong model.

**Shot choice.** For each cell we compute the probability that it currently holds an undamaged segment. That probability combines the frozen-target hypotheses with the free ships' occupancy under each `q`, weighted by the model weights. We shoot the cell with the highest probability.

**Sonar (Bayes and value of information).** The sonar likelihood is the published sensor model, renormalised at the board edge (`sonar_likelihood` and `sonar_posterior`). A reading updates each ship's placement distribution through the distribution of segments in the 3×3 region, which combines all ships' region counts by convolution. We scan only when no unresolved hit remains and the hunt map is flat (from our 13th turn on, peak probability below 0.30 and below 2.25× the mean). In that case a shot is unlikely to hit, and a scan is worth more. The scan centre maximises the expected information about the region's count.

**Defence.** For placement we sample 48 legal fleets and keep the one least exposed to a standard density shooter. Until we are hit, we move toward cells that a miss-trusting density shooter has probably already fired at (`swept_move`). We never see enemy misses, so we simulate such a shooter, with every shot a miss, to estimate how likely each cell was already shot, and step into those cells and away from cells it is about to fire at. A shooter that treats a miss as permanent then wastes its search on a cell we now occupy. After a hit, we move the ship that most reduces risk around the rival's recent hits.

### Baseline against improved version

All comparisons used the official engine through a simulator that reproduces the judge exactly. We checked it on 19 seeds with zero differences. Pairings used matched seeds with sides swapped, and we report 95% Wilson intervals.

| Shooter | Mean turns to sink (fleets sunk / 400): stationary | 25% movers | always moving |
|---|---:|---:|---:|
| Classic placement density (misses permanent) | 44.7 (400) | 115.1 (127) | 130.5 (71) |
| Our adaptive filter, conditional sonar | 45.3 (400) | 59.3 (394) | 64.0 (393) |

The classic method is equally fast against still fleets but fails against moving ones, because it treats an old miss as proof. Our final agent wins 98.2% of games against `demo_a` and 91.0% against a classic density shooter (400 games each).

To check against the opponents we will actually meet, we also wrote eight classmate-style agents from the template and course material (hunt-and-parity, classic density shooters that never move, move 25% or always, a q=0.25 filter with naive sonar, a decaying-miss shooter, edge-hugging and clustered placements, evade-after-hit). Against them the `swept_move` defence raised our mean win rate from 85.5% to 89.0% (1,200 games each, 95% intervals about ±0.7). It won 54.4% [51.6, 57.2] head-to-head against the previous version (1,200 games). The gain is against shooters that trust old misses (+3 to +9 points) and zero against filters that forget them (`results/battleship/exp_refine_b/REPORT.md`).

Adding the edge-heavy prior models (round C) raised our win rate from 68.5-68.8% to 94.8-96.5% against the edge-first hunter `edge_counter` and from 75.5-75.8% to 85.5-86.8% against the edge-hugging classmate cm7, on two independent seed blocks. It won 59.4% and 61.0% head-to-head against the previous version (1,600 games each, intervals about ±2.4). The classmate-pool mean (12 opponents, 400 games each) rose from 89.2% and 88.9% to 91.4% and 91.4%. The price is about 1 to 2 points against centre-first or checkerboard shooters, which spend their early shots where the edge prior is wrong (`results/battleship/exp_refine_c/REPORT.md`). Two other round-C ideas (edge-triggered inward movement, a forgetting-aware swept map) did not help.

Defence was chosen for its worst case across seven hunting styles (edge-first, perimeter-first, centre-first, checkerboard, density, our own filter, and an edge hunter that expects inward drift). The previous edge-only defence lost badly to an edge-first hunter. The new placement raised the worst case from 64.1 to 70.0 turns, and our win rate against that hunter from 57.2% to 68.8%. Head-to-head against the previous version it ties (50.6%, 1,200 games).

Changes that did not help, kept for honesty:
- A single fixed `q` is best only against the movement profile it was tuned for.
- Early sonar was no better than conditional sonar.
- Whole-fleet sampling, value-of-information sonar and lookahead targeting all tied with the simpler filter.

### Time and memory

The filter is vectorised with NumPy over a few hundred placements per ship. A whole game uses 0.03–0.06 s of the 5 s clock. We emulated a slow Colab machine with Linux and Python 3.12 in a container throttled to one CPU and to a quarter of a CPU, with the judge's memory limit enforced. The worst game used about 1 s, with no incidents.

Every answer passes through a safety layer:
- If `time_remaining_s` falls below 1 s, the filter is skipped and a cheap hunt-and-target fallback shoots next to an unsunk hit or on a checkerboard cell.
- Any exception, out-of-board shot, illegal move or invalid placement is caught. A legal answer replaces it, or for placement, the judge places the fleet at random.

`tests/test_battleship_safety.py` covers these cases.

### Limits

- Free ships are modelled independently per length, so correlations between ships are only approximated. Whole-fleet particle filtering did not help within our time budget.
- The transition model assumes uniform moves. A rival that moves its ships in a purposeful way is matched only roughly, by the closest `q` mixture.
- Our tests used opponents we wrote ourselves, including eight guessed at from the template and course material. Real teams may hunt in ways we did not try. The `swept_move` model assumes a density shooter that trusts old misses, and gives no benefit against one that does not. Our weakest matchups are now filter shooters with sonar (cm5, about 83-85%) and shooters that forget misses (cm6, about 85-86%); the edge-prior models lifted edge-hugging fleets from about 72% to about 86%.
- We use only a small fraction of the clock. Giving the same filter more compute (9 movement hypotheses, 4× wider hit beam) did not help (47.8% head-to-head), nor did whole-fleet sampling or lookahead targeting, so the remaining gains are more likely in modelling how real rivals move and hunt than in more search.

## Use of generative AI

We used AI coding assistants (Claude, and GPT models through Codex and Cursor) to help write the experiment harness and candidate agents, and to run and summarise the experiments. We reviewed the results, re-ran the key checks ourselves, and can explain every algorithm above.
