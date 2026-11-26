#!/usr/bin/env bash
# Imitate a slow Colab machine: Linux, Python 3.12, throttled CPU, judge memory limit enforced.
# Usage: scripts/colab_check.sh [CPUS] [AGENT] [SEEDS]   e.g. scripts/colab_check.sh 0.5
set -euo pipefail
CPUS="${1:-1}"
AGENT="${2:-teams/our_team/battleship_agent.py}"
SEEDS="${3:-10}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
docker run --rm ${PLATFORM:+--platform=$PLATFORM} --cpus="$CPUS" --memory=4g -v "$ROOT":/work:ro -w /work python:3.12-slim bash -c "
  pip install -q --root-user-action=ignore --disable-pip-version-check -r official_kit/requirements.txt >/dev/null 2>&1 &&
  python -c 'import platform,numpy; print(\"python\", platform.python_version(), \"numpy\", numpy.__version__, \"cpus=$CPUS\")' &&
  python -B scripts/colab_check.py '$AGENT' --seeds $SEEDS"
