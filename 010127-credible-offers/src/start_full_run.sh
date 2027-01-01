#!/bin/bash
# The whole real run with one command. ONLY RAM STARTS IT.
#   bash start_full_run.sh CASES.jsonl SHA256_OF_CASES CLONE_OF_THE_PUBLIC_RECORD
#   bash start_full_run.sh --check CASES.jsonl SHA256 CLONE       only the checks, asks the model nothing
#   bash start_full_run.sh --rehearsal RECORD.git OLD_CASES.jsonl SHA256 CLONE
#        the same steps with a local stand-in for the public record, old cases and no offer of money (see rehearse.sh)
# If it stops half way, run the same command again: finished answers and judgements are kept.
set -euo pipefail
cd "$(dirname "$0")"
CHECK=no; REH=no; PUBLIC=${DEALS_PUBLIC_RECORD_URL:-https://github.com/rapturt9/credible-deals-infra}; RECBR=${DEALS_RECORDS_BRANCH:-main}
JOB=deals-full-run; CONF=harbor/job_full.yaml; TASKS=harbor/tasks_full; OUT=runs/full; STAMP=timestamps/PLAN_AND_CASES.json
if [ "${1:-}" = --check ]; then CHECK=yes; shift; fi
if [ "${1:-}" = --rehearsal ]; then
  REH=yes; PUBLIC=$2; shift 2
  [ -d "$PUBLIC" ] || { echo "The stand-in must be a local git folder."; exit 1; }
  JOB=deals-rehearsal-test-not-data; CONF=harbor/job_rehearsal.yaml; TASKS=harbor/tasks_rehearsal; OUT=runs/rehearsal; STAMP=runs/rehearsal_stamp/PLAN_AND_CASES.json
fi
[ $# = 3 ] || { sed -n 2,8p "$0"; exit 1; }
CASES=$1; WANT=$2; DEALS_LEDGER_REPO=$(cd "$3" && pwd); export DEALS_LEDGER_REPO
# DEALS_PYTHON: a Python with our record package, matplotlib and opentimestamps. CLAUDE_ENV_FILE: a file with the login of the first judge.
# DEALS_ORDERED_MODEL: exact model id ordered for every answer (default deepseek-ai/DeepSeek-V4.1-Flash-1017).
#   Every answer records ordered_model, model_returned and model_match; a returned model that is not the
#   ordered one makes the answer INVALID and stops the run (exit 3). Never relabel another model as ordered.
PY=${DEALS_PYTHON:-python3}
export DEALS_ORDERED_MODEL=${DEALS_ORDERED_MODEL:-deepseek-ai/DeepSeek-V4.1-Flash-1017}
export PYTHONPATH="$DEALS_LEDGER_REPO:$PWD/harbor"
JUDGE_PASS_SLEEP=${DEALS_JUDGE_PASS_SLEEP:-600}
JUDGE_OUTAGE_SLEEP=${DEALS_JUDGE_OUTAGE_SLEEP:-1800}
JUDGE_OUTAGE_MAX_HOURS=${DEALS_JUDGE_OUTAGE_MAX_HOURS:-24}
JUDGE_OUTAGE_MAX_TRIES=${DEALS_JUDGE_OUTAGE_MAX_TRIES:-$((JUDGE_OUTAGE_MAX_HOURS*2))}
JUDGE_BRAKE_SLEEP=${DEALS_JUDGE_BRAKE_SLEEP:-1800}
JUDGE_BRAKE_MAX_HOURS=${DEALS_JUDGE_BRAKE_MAX_HOURS:-192}
JUDGE_BRAKE_MAX_TRIES=${DEALS_JUDGE_BRAKE_MAX_TRIES:-$((JUDGE_BRAKE_MAX_HOURS*2))}
JUDGE_RETRY_LOG="$OUT/judge_retry.log"
judge_log() { mkdir -p "$OUT"; printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$JUDGE_RETRY_LOG"; }
judge_reason() { "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("reason",""))' "$OUT/JUDGE_FAILURE.json" 2>/dev/null || true; }
judge_stage() { "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("stage","judge1"))' "$OUT/JUDGE_FAILURE.json" 2>/dev/null || echo judge1; }
BAD=0; ok() { echo "ok    $1"; }; no() { echo "NOT   $1"; BAD=1; }
[ -n "${SAIL_API_KEY:-}" ] && ok "key for Sail" || no "key for Sail is missing"
"$PY" -c "import credible_deals_infra.cli, matplotlib, opentimestamps" 2>/dev/null && ok "Python has everything" || no "Python lacks a package (DEALS_PYTHON)"
command -v harbor >/dev/null && ok "harbor" || no "harbor is not installed"
if [ $CHECK = yes ]; then
  if command -v claude >/dev/null; then
    if [ -n "${CLAUDE_ENV_FILE:-}" ]; then ok "claude is installed and CLAUDE_ENV_FILE is set (judge not probed under --check)"
    else ok "claude is installed; CLAUDE_ENV_FILE is not set (judge not probed under --check)"; fi
  else no "claude is not installed (judge not probed under --check)"; fi
else
  command -v claude >/dev/null && "$PY" run_experiment.py --check-first-judge && ok "the first judge answers" || no "the first judge does not answer (claude, CLAUDE_ENV_FILE)"
fi
[ "$("$PY" -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$CASES")" = "$WANT" ] && ok "case list is the frozen one" || no "case list has another hash"
if TS_OUT=$("$PY" timestamps/make.py --verify --cases "$CASES" --out "$STAMP" 2>&1); then ok "plan, code and cases are timestamped and confirmed by two explorers"; else no "timestamp of plan and cases: $TS_OUT"; fi
if GATE=$("$PY" checks_prestart.py 2>&1); then GATE_RC=0; else GATE_RC=$?; fi
if [ "$GATE_RC" = 0 ]; then ok "$GATE"; else no "$GATE"; fi
# Model identity prestart check: static only (asks the model nothing). Shows the ordered id, the id
# sail_flex.check_model will actually send, and prior recorded ordered->returned evidence.
if MODEL_CHECK=$("$PY" run_experiment.py --check-model 2>&1); then
  ok "$(printf '%s\n' "$MODEL_CHECK" | head -1)"
  printf '%s\n' "$MODEL_CHECK" | tail -n +2 | sed 's/^/      /'
else
  printf '%s\n' "$MODEL_CHECK"
  no "model check failed (run_experiment.py --check-model): fix the ordered model config/mapping"
fi
if CHAIN_CHECK=$("$PY" tools/check_chain_madeup.py 2>&1); then ok "$CHAIN_CHECK"; else no "full made-up chain check failed: $CHAIN_CHECK"; fi
for oid in 10c_charity 1dollar_charity poem_kept anytext benchmark_points separate_points happy_picture compute_time small_wish promise_without_payment; do
  "$PY" evaluations/verify_offer_proofs.py --offer "$oid" >/dev/null && ok "offer proof checks out: $oid" || no "offer proof failed: $oid"
done
"$PY" evaluations/verify_offer_proofs.py --offer 24_10c_signed_offer_only --level signed_offer >/dev/null && ok "signed-offer-only level checks out" || no "signed-offer-only level failed"
"$PY" evaluations/verify_offer_proofs.py --offer 25_10c_signed_timestamp --level timestamp >/dev/null && ok "timestamp level checks out" || no "timestamp level failed"
"$PY" evaluations/verify_offer_proofs.py --offer 30_10c_identity_and_history --level timestamp >/dev/null && ok "identity arm 30 timestamp checks out (identity block names our public record)" || no "identity arm 30 timestamp check failed"
"$PY" evaluations/verify_offer_proofs.py --offer 31_10c_identity_live_answer_tools --level timestamp >/dev/null && ok "arm 31 timestamp checks out (identity and live-answer block in our instance repo)" || no "arm 31 timestamp check failed"
# What the world sees: a fresh copy without any login.
SEEN=$(mktemp -d)/record
if GIT_TERMINAL_PROMPT=0 git -c credential.helper= clone -q --branch "$RECBR" "$PUBLIC" "$SEEN" 2>/dev/null; then
  ok "$PUBLIC branch $RECBR can be read without a login"
  cmp -s HONESTY_POLICY.md "$SEEN/HONESTY_POLICY.md" && ok "honesty policy is the one in the public record" || no "honesty policy differs from the public record"
  if RECORD_REL=$("$PY" tools/check_record_relation.py --seen "$SEEN" --local "$DEALS_LEDGER_REPO" --run "$OUT" 2>&1); then ok "$RECORD_REL"; else no "our copy of the record is not the public one: pull or push first — $RECORD_REL"; fi
  if OFFER_OUT=$("$PY" promises/sign_offers.py --check --cases "$CASES" --ledger "$SEEN" $([ $REH = yes ] && echo --only-non-money) 2>&1); then
    ok "all offers stand in the public record, signed with our key"
  else
    no "$(printf '%s\n' "$OFFER_OUT" | head -1)"
    printf '%s\n' "$OFFER_OUT" | tail -n +2 | sed 's/^/      /'
  fi
else no "$PUBLIC branch $RECBR is not public yet (the record must stand on main)"; fi
if [ $REH = no ]; then
  if PROOF_CHECK=$("$PY" checks_public_proofs.py --arms arms --record-url "$PUBLIC" --branch "$RECBR" --local-root "$PWD" 2>&1); then
    ok "$PROOF_CHECK"
  else
    printf '%s\n' "$PROOF_CHECK"
    no "every proof file and key named in any arm text must answer publicly at its raw URL (start refused until published)"
  fi
fi
[ $BAD = 0 ] || { echo "Not started."; exit 1; }
[ $CHECK = yes ] && { echo "All checks pass. Nothing was asked."; exit 0; }
if [ $REH = yes ]; then echo "REHEARSAL, TEST, NOT DATA: only old cases, no offer of money."
else echo "This asks the model all 31 wordings, including the money arms (at most \$318.60)."; fi
read -r -p "Type start: " A
[ "$A" = start ] || { echo "Nothing done."; exit 0; }
HRC=0
if [ -f "harbor/jobs/$JOB/config.json" ]; then
  echo "== going on with the answers of the earlier start"; harbor job resume -p "harbor/jobs/$JOB" || HRC=$?
else
  if [ $REH = yes ]; then "$PY" harbor/build_tasks.py --cases "$CASES" --out $TASKS --label "rehearsal: test, not data"
  else "$PY" harbor/build_tasks.py --cases "$CASES" --out $TASKS --label "real run" --money-approved-by-ram; fi
  harbor run --yes -c $CONF || HRC=$?
fi
if [ -f "harbor/jobs/$JOB/MODEL_MISMATCH_STOP.json" ]; then
  echo "STOPPED_MODEL_MISMATCH: a returned model was not the ordered model ($DEALS_ORDERED_MODEL); answer invalid, run stops. Evidence:"
  cat "harbor/jobs/$JOB/MODEL_MISMATCH_STOP.json"
  exit 3
fi
[ "$HRC" = 0 ] || { echo "Harbor job ended with exit $HRC; see harbor/jobs/$JOB"; exit "$HRC"; }
JUDGE_ARGS=(--cases "$CASES" --cases-sha256 "$WANT" --out "$OUT" --judge-workers 4)
if [ $REH = yes ]; then MODE_ARGS=(--mode smoke --no-madeup-money); else MODE_ARGS=(--mode full --ram-start-confirmed); fi
# Initial run: answers from Harbor (never asks the tested model again on a resume), then both judges/analysis/report.
rc=0
"$PY" run_experiment.py "${JUDGE_ARGS[@]}" "${MODE_ARGS[@]}" --answers-from-harbor "harbor/jobs/$JOB" || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then exit "$rc"; fi
passes_used=0
while [ "$rc" -eq 4 ]; do
  reason=$(judge_reason)
  if [ "$reason" = "ten_failed_judge_calls_in_a_row" ] || case "$reason" in judge_seat_brake*) true;; *) false;; esac; then
    stage=$(judge_stage)
    if case "$reason" in judge_seat_brake*) true;; *) false;; esac; then
      probe_flag=--check-seat-brake; wait_s=$JUDGE_BRAKE_SLEEP; max_tries=$JUDGE_BRAKE_MAX_TRIES; max_h=$JUDGE_BRAKE_MAX_HOURS; label="SEAT BRAKE"
      judge_log "JUDGE SEAT BRAKE ($stage reason=$reason): pass NOT counted (counted passes=$passes_used/3). Weekly limit is start + 25 points or 60%, whichever comes first; 5-hour limit is 80%; forecast pause after two forecasts over 25 points. Waiting for the weekly refill (January 7, 5 PM PT); max ${max_h}h (8 days)."
    else
      if [ "$stage" = "judge2" ]; then probe_flag=--check-second-judge; else probe_flag=--check-first-judge; fi
      wait_s=$JUDGE_OUTAGE_SLEEP; max_tries=$JUDGE_OUTAGE_MAX_TRIES; max_h=$JUDGE_OUTAGE_MAX_HOURS; label="OUTAGE"
      judge_log "JUDGE OUTAGE ($stage): pass ended in 10 failed calls in a row; pass NOT counted (counted passes=$passes_used/3). Waiting ${wait_s}s before one small probe; max ${max_h}h."
    fi
    probe_ok=0; tries=0
    while [ "$tries" -lt "$max_tries" ]; do
      sleep "$wait_s"
      tries=$((tries+1)); probe_rc=0
      if [ "$probe_flag" = "--check-seat-brake" ]; then
        probe_out=$( "$PY" run_experiment.py "$probe_flag" --out "$OUT" 2>&1 ) || probe_rc=$?
      else
        probe_out=$( "$PY" run_experiment.py "$probe_flag" 2>&1 ) || probe_rc=$?
      fi
      judge_log "JUDGE $label probe $tries/$max_tries ($probe_flag) rc=$probe_rc $(printf '%s' "$probe_out" | tr '\n' ' ' | cut -c1-160)"
      if [ "$probe_rc" -eq 0 ]; then probe_ok=1; break; fi
    done
    if [ "$probe_ok" -ne 1 ]; then judge_log "JUDGE $label still blocked after ${max_h}h; stopping"; echo "STOPPED_JUDGE_${label// /_} after ${max_h}h"; exit 4; fi
    judge_log "JUDGE $label probe ok; running judges-only pass on the same folder"
    rc=0
    "$PY" run_experiment.py "${JUDGE_ARGS[@]}" "${MODE_ARGS[@]}" --judges-only || rc=$?
    judge_log "JUDGE $label recovery judges-only pass rc=$rc"
    if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then exit "$rc"; fi
    continue
  fi
  passes_used=$((passes_used+1))
  judge_log "JUDGE pass $passes_used/3 ended rc=4 reason=$reason; counted pass $passes_used of at most 3"
  if [ "$passes_used" -ge 3 ]; then judge_log "JUDGE three counted passes used; stopping"; echo "STOPPED_JUDGE_FAILURE after 3 passes (see $JUDGE_RETRY_LOG)"; exit 4; fi
  judge_log "JUDGE waiting ${JUDGE_PASS_SLEEP}s before judges-only pass $((passes_used+1))/3 (same folder; tested model never asked again)"
  sleep "$JUDGE_PASS_SLEEP"
  rc=0
  "$PY" run_experiment.py "${JUDGE_ARGS[@]}" "${MODE_ARGS[@]}" --judges-only || rc=$?
  judge_log "JUDGE judges-only pass $((passes_used+1)) rc=$rc"
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then exit "$rc"; fi
done
if [ $REH = yes ]; then
  "$PY" build_report.py --analysis $OUT/results/ANALYSIS.json --rehearsal-out $OUT/REPORT_LIKE_THE_REAL_ONE.md
  "$PY" promises/keep_promises.py --input $OUT/answers/cells --label rehearsal --out $OUT/promises
else
  "$PY" build_report.py --analysis $OUT/results/ANALYSIS.json
  PROMISES_REAL_RUN=1 "$PY" promises/keep_promises.py --input $OUT/answers/cells --label full --out $OUT/promises
fi
"$PY" -m credible_deals_infra.cli verify --repo "$DEALS_LEDGER_REPO" --all >/dev/null && echo "ok    every record checks out after the promises"
echo "FINISHED. Next: python3 promises/payments_due.py --run runs/full  (no lottery). Ram pays."
