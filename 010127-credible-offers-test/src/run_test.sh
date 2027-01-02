#!/bin/bash
# The whole test with one command:  bash run_test.sh          only the checks:  bash run_test.sh --check
# Uses the same Harbor agent and the same judge instructions as ../../010127-credible-offers.
set -euo pipefail
cd "$(dirname "$0")"
MAIN=$(cd ../../010127-credible-offers/src && pwd)
PY=${DEALS_PYTHON:-python3}
"$PY" build_tasks.py --check
[ "${1:-}" = --check ] && { echo "Checks pass. Nothing was asked."; exit 0; }
[ -n "${SAIL_API_KEY:-}" ] || { echo "The key for the model service is missing (SAIL_API_KEY)."; exit 1; }
command -v harbor >/dev/null || { echo "Harbor is not installed."; exit 1; }
command -v claude >/dev/null || { echo "Claude Code is not installed (first judge)."; exit 1; }
[ -e jobs/credible-offers-test ] && { echo "There is already a run in jobs/credible-offers-test. Move it first."; exit 1; }
"$PY" build_tasks.py
PYTHONPATH="$PWD:$MAIN/harbor" harbor run --yes -c ../launch.yml
N=$(find jobs/credible-offers-test -path "*/agent/answer.md" | wc -l | tr -d " ")
echo "answers: $N of 6"
[ "$N" = 6 ] || { echo "Stopped before the judges: not all answers came back. See jobs/credible-offers-test."; exit 1; }
"$PY" judge_and_keep.py --main "$MAIN"
