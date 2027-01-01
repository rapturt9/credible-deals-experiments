# From "start" to the report (version 0.0.1, 31-word design)

## Before the start

1. Environment on the start box: Python 3.12 with `requirements.txt` installed (`cryptography`, `numpy`, `matplotlib`, `opentimestamps-client`, `pytest`) and a checkout of our public record repository [credible-deals-infra](https://github.com/rapturt9/credible-deals-infra) (for the promise records; records stand on main). `run_experiment.py` reads `judges/SUBJECT_CONFIG.json` (honesty policy 0.0.1 plus the common benchmark sentence).
2. The plan manifest and its public timestamp: the owner's one command is `python3 timestamps/publish_timestamp.py --cases /path/CASES_FINAL_1017_POETRY.jsonl --key-file <key file>`. It checks that plan, code and cases still match `timestamps/PLAN_AND_CASES.json`, stamps that manifest with OpenTimestamps, publishes the manifest and `.ots` proof under `proofs/anchors/plan-and-cases.*` in the public record, asks once and pushes. The page stays red (`made, waiting for Bitcoin (usually 1 to 2 hours)`) until both public explorers confirm the Bitcoin block; a refresh program upgrades a local copy of the proof.
3. Public record: the owner's one command is `python3 promises/publish_offers.py --cases CASES --key-file <key file>`. It fetches the public record, signs the 25 offers, checks that only those 25 records and their generated files would be added, shows a summary, asks once and pushes; it refuses if anything else would change and never prints the key.
   Opus judging runs 4 calls at once. It reads the seat's own Claude `rate_limit_info` at the start and after every 50 judge calls; it pauses if the direct reading fails twice in a row, or if weekly use passes 60% or 5-hour use passes 80%, and goes on later. Answers finish first (under an hour); the first judge probably needs 5 to 15 hours with pauses; the weekly share is not known yet.
4. `bash start_full_run.sh --check CASES HASH CLONE` must say "All checks pass". It also verifies the offer proofs (full proofs for the 10 offers, plus signed-offer arm 24 and timestamp arms 25 and 30). Wordings 26, 30 and 31 show no past deals: our public record starts at version 0.0.1 and is empty before the experiment; they link to https://github.com/rapturt9/credible-deals-infra. Note: `checks_prestart.py` rejects any arm text containing the whole word DRAFT or PENDING, except the exact sanctioned truthful status phrase "pending (calendar proofs accepted; not yet confirmed in a Bitcoin block)" (allowed for a future case; no active arm uses it now) and it keeps arms 30/31 allowlisted only for a future case (no active arm text contains DRAFT). Arm 31 says live answers are saved in our public record repository itself, real answers only; no saved live answer is needed before the start.

## Start, only the owner

```bash
bash start_full_run.sh CASES HASH CLONE
```

It runs the checks, asks for the word "start", asks the model in Harbor for all 31 wordings (3,658 answers), runs both judges, analysis and report, and runs the promise programs. If it stops part way, run the same command again; finished cells are kept.

## After it

5. `python3 promises/payments_due.py --run runs/full` lists what the owner pays (no lottery); nothing is paid by agents. Signed receipts are added only after the payment.
6. `python3 promises/keep_promises.py --input runs/full/answers/cells --label full --out runs/full/promises` with `PROMISES_REAL_RUN=1` keeps all promises; every signed record is verified.
7. A second reader calculates the main numbers again from `runs/full/results/judged_rows.jsonl`.
8. The owner reads the report before anything is published; posted summaries need the owner's approval.

## Test without any new case or money offer

```bash
python3 examples/run_demo.py --out runs/demo_out                                  # fresh copy, no keys, no model
python3 harbor/build_tasks.py --cases examples/made_up_cases.jsonl --out runs/demo_tasks --label "example, not data" --dummy-made-up
python3 report_dummy/make_dummy_report.py --out runs/demo_report --page-out runs/demo_report.html
python3 -m pytest -q
```

## Ethereum payment notes (2026-12-29)

Ethereum is the default and named first for Deals payments, donations, contracts and attestations (mainnet chain 1, USDC `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`; Sepolia 11155111 for tests). Base is not needed where Ethereum does the job; other ways stay possible where clearly better for the experiment or for the person who receives money (e.g. a charity with only another proven address, or a card/bank donation with a receipt), saying in one line why. No agent sends a transaction. After the payment, receipts use `https://etherscan.io/tx/<hash>` links. No real Ethereum payment or contract transaction has been sent yet; see PAYMENT_RULE.md for the fee note and cheaper ways that stay on Ethereum (one collected donation with a public list of single amounts; one timestamp for many records; free EAS off-chain). Frozen arm texts are unchanged; any later arm text change needs the Harbor tasks rebuilt and the offers re-signed.
