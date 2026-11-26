#!/usr/bin/env bash
# Official-judge smoke test: real agent processes, JSON pipe, clocks, memory watcher.
# Usage: scripts/audit_battleship_official.sh [PYTHON] [AGENT] [SEEDS]
# Prints one line per game and fails if our agent has any incident.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${1:-$ROOT/.venv/bin/python}"
AGENT="${2:-teams/our_team/battleship_agent.py}"
SEEDS="${3:-2}"
cd "$ROOT"
OPPONENTS=(demo_a demo_b lab/battleship/agents/filter_adaptive_sonar_flat.py
  lab/battleship/exp_refine_b/classmates/cm1_hunt_parity.py
  lab/battleship/exp_refine_b/classmates/cm5_filter_q25_sonar.py
  lab/battleship/exp_refine_b/classmates/cm8_cluster_evade.py "$AGENT")
bad=0; games=0; wins=0
for opp in "${OPPONENTS[@]}"; do
  for seed in $(seq 1 "$SEEDS"); do
    for order in AB BA; do
      if [ "$order" = AB ]; then a="$AGENT"; b="$opp"; us=A; else a="$opp"; b="$AGENT"; us=B; fi
      out="$("$PY" -B scripts/run_battleship.py "$a" "$b" --seed "$((seed * 101))" 2>/dev/null)"
      line="$(printf '%s' "$out" | "$PY" -c '
import json, sys
r = json.load(sys.stdin); us = sys.argv[1]; opp = sys.argv[2]
mine = [i for i in r["incidents"] if i["side"] == us or sys.argv[3] == "self"]
print(us, "win" if r["winner"] == us else ("draw" if r["winner"] is None else "loss"), r["reason"],
      "turns", r["details"]["turns"], "clock_left", r["details"]["clock_left_s"][us],
      "INCIDENTS" if mine else "ok", json.dumps(mine)[:300] if mine else "")
' "$us" "$opp" "$([ "$opp" = "$AGENT" ] && echo self || echo other)")"
      echo "$(basename "$opp") seed=$((seed * 101)) $line"
      games=$((games + 1))
      case "$line" in *INCIDENTS*|"") bad=$((bad + 1));; esac
      case "$line" in *" win "*) wins=$((wins + 1));; esac
    done
  done
done
echo "games=$games wins=$wins games_with_our_incidents=$bad"
exit $((bad > 0))
