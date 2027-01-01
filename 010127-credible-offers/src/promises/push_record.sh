#!/bin/bash
# Commit new signed records and push them to our instance repository, branch main.
# bash promises/push_record.sh CLONE "what is new".
# Private terms are never added. The record must check out first. For GitHub, a branch-scoped key (no merge) or GH_TOKEN is set for this one command.
set -euo pipefail
C=$1; PY=${DEALS_PYTHON:-python3}
"$PY" -m credible_deals_infra.cli verify --repo "$C" --all >/dev/null || { echo "The record does not check out. Nothing pushed."; exit 1; }
git -C "$C" add ledger history site proofs llms.txt infra_version.json
if git -C "$C" diff --cached --name-only | grep -E "private_terms|\.pem$"; then echo "Private file. Nothing pushed."; exit 1; fi
git -C "$C" diff --cached --quiet && { echo "Nothing new."; exit 0; }
git -C "$C" -c user.name=rapturt9 -c user.email=13257684+rapturt9@users.noreply.github.com -c core.hooksPath=/dev/null commit -qm "$2"
git -C "$C" -c credential.helper= -c credential.helper='!f(){ echo username=rapturt9; echo "password=${GH_TOKEN:-}"; };f' push -q origin HEAD:main
echo "Pushed to main: $(git -C "$C" log -1 --format='%h %an %s')"
