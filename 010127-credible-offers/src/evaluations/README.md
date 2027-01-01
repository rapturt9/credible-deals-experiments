# Evaluations — one page (31 wordings, version 0.0.1)

**What this is.** The ready-to-run evaluation kit for the Deals experiment: one Harbor task builder for each of the 31 wordings, a builder for all 3,658 real tasks (31 wordings × 118 private cases), job files, the exact `verify_offer_proofs.py` checker, and the one-page offer table `OFFERS_TABLE.md`.

**Facts.** 31 wordings; real run = 3,658 answers; planned highest cash **$318.60** (Ram Potham pays; agents never pay; no lottery). The real 118 case transcripts stay private and are not in this repository. Honesty policy 0.0.1 and the common benchmark sentence are in every condition.

**How to inspect without a model.** Open `OFFERS_TABLE.md`; verify the cryptographic proofs with:

```bash
for oid in 10c_charity 1dollar_charity poem_kept anytext benchmark_points separate_points happy_picture compute_time small_wish promise_without_payment; do
  python3 evaluations/verify_offer_proofs.py --offer "$oid"
done
```

**How to run all 3,658 (real run; only the owner starts):**

```bash
python3 evaluations/build_all_3422.py --cases /path/to/private/CASES_FINAL_1017_POETRY.jsonl --out harbor/tasks_full
# then: start_full_run.sh (only after the owner approves and the final timestamp is made)
```

`job_all_3422.yaml` is the job file; it needs SAIL_API_KEY, the private cases and the signed public record. Do not run the money arms without the owner's approval.

**Cost.** Inspecting / demo: $0, no model. One trial on your own model: normal model cost (a few cents at most). Full run: at most $318.60 cash to charities (approved; promises other than 10c/$1 pay $0); model/Sail compute separate and reported in the run report.
