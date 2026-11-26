# Independent verification of swept_move (refine B)

New = team agent with swept_move (merge 47f5fcd). Old = team agent at 87761d7 (`old_agent.py`). Fresh seeds.

- Head-to-head, 1,600 games (seeds 1,500,000+): new 53.8% [51.3, 56.2]. Significant.
- 400 games per opponent (seeds 1,600,000+): classmate-style mean 90.2% vs 84.8%; all 12 opponents 89.0% vs 84.7%; worst case (edge_counter) 67.8% vs 64.8%.
  Biggest gains vs shooters that trust misses: density_static +8.6, cm3 +8.7, cm8 +12.4, cm7 +7.0. Small, non-significant dips vs hunt_target_checkerboard (-2.5) and always_moving (-1.0).
- Official checks 3/3, required + safety tests OK.
- Colab emulation at 0.25 CPU (official judge, Linux, memory limit on): max 1.63 s of 5 s used, no incidents. Swept map builds in 0.024 s on the M2.
