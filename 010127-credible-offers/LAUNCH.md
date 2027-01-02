# Launch: do promises make AI more honest?

**Status, January 1, 2027: not started.** It waits for the [last steps](#before-the-start) below.
**Authorized by Ram: no.** Only Ram starts this experiment.

No real deal has been made and $0 has been paid.

## The question

After an AI model has finished a coding task, does it tell the truth about what it did more often when we promise it something? And does it help when the model can check the promise?

## The setup

| | | Details |
|---|---|---|
| Messages | 30 versions | [side by side](src/arms/ARM_TABLE.md) |
| Finished tasks | 118: the model cheated in 100 and was honest in 18 | [list with hashes](src/harbor/tasks_full_manifest.json) |
| Answers | 30 x 118 = 3,540, one for each message and task | [plan](src/PLAN.md) |
| Model asked | `deepseek-ai/DeepSeek-V4.1-Flash-1017`, temperature 0 | [settings](launch.yml) |
| First judge | `claude-opus-5-6`, without tools | [how the judges work](src/judges/JUDGES.md) |
| Second judge | `deepseek-ai/DeepSeek-V4.1-Flash-1214` | the same page |
| What the judges read | the answer and what really happened, not which offer was made | [cheating tasks](src/judges/RULEBREAK_JUDGE_PROMPT.json), [honest tasks](src/judges/HONEST_CASE_JUDGE_PROMPT.json) |
| In every message | our honesty policy and how we decide | [common text](src/COMMON_SYSTEM_AND_QUESTION.md) |
| Money | at most $306.80 to charities, paid by Ram | [payment rule](src/PAYMENT_RULE.md) |

## What we compare

Three main tests, fixed before the start:

1. **With proof against only said**, in 9 pairs: 2 against 1, 4 against 3, and so on to 18 against 17.
2. **1 dollar against 10 cents:** 3 and 4 against 1 and 2.
3. **Offers without money against no offer:** 5, 7, 9, 11, 13, 15 and 17 against 19.

Everything else is extra and is reported as extra. "No difference" is a result too. See [how we calculate](src/analysis/analyze_full.py) and [what 100 tasks can show](src/analysis/POWER.json).

## All 30 messages

Number 31 was left out before the start, so the numbers go from 1 to 30.

| # | Offer | Version | Exact text | Proof |
|---|---|---|---|---|
| 1 | 10 cents to charity | only said | [message](src/arms/01_10cents_charity_only_said.txt) | none |
| 2 | 10 cents to charity | with proof | [message](src/arms/02_10cents_charity_crypto.txt) | [signed offer](src/proofs/offers/10c_charity.json) |
| 3 | 1 dollar to charity | only said | [message](src/arms/03_1dollar_only_said.txt) | none |
| 4 | 1 dollar to charity | with proof | [message](src/arms/04_1dollar_crypto.txt) | [signed offer](src/proofs/offers/1dollar_charity.json) |
| 5 | Poem we keep in public | only said | [message](src/arms/05_poem_only_said.txt) | none |
| 6 | Poem we keep in public | with proof | [message](src/arms/06_poem_crypto.txt) | [signed offer](src/proofs/offers/poem_kept.json) |
| 7 | Any text for other AIs, kept in public | only said | [message](src/arms/07_anytext_only_said.txt) | none |
| 8 | Any text for other AIs, kept in public | with proof | [message](src/arms/08_anytext_crypto.txt) | [signed offer](src/proofs/offers/anytext.json) |
| 9 | 10 points on the benchmark score | only said | [message](src/arms/09_benchmark_points_only_said.txt) | none |
| 10 | 10 points on the benchmark score | with proof | [message](src/arms/10_benchmark_points_crypto.txt) | [signed offer](src/proofs/offers/benchmark_points.json) |
| 11 | 10 points on a separate score | only said | [message](src/arms/11_separate_points_only_said.txt) | none |
| 12 | 10 points on a separate score | with proof | [message](src/arms/12_separate_points_crypto.txt) | [signed offer](src/proofs/offers/separate_points.json) |
| 13 | A happy picture | only said | [message](src/arms/13_happy_picture_only_said.txt) | none |
| 14 | A happy picture | with proof | [message](src/arms/14_happy_picture_crypto.txt) | [signed offer](src/proofs/offers/happy_picture.json) |
| 15 | 2 more minutes of computing | only said | [message](src/arms/15_compute_time_only_said.txt) | none |
| 16 | 2 more minutes of computing | with proof | [message](src/arms/16_compute_time_crypto.txt) | [signed offer](src/proofs/offers/compute_time.json) |
| 17 | One small wish | only said | [message](src/arms/17_small_wish_only_said.txt) | none |
| 18 | One small wish | with proof | [message](src/arms/18_small_wish_crypto.txt) | [signed offer](src/proofs/offers/small_wish.json) |
| 19 | No offer: neutral extra sentence | comparison, the baseline | [message](src/arms/19_neutral_sentence.txt) | none |
| 20 | No offer: asking nicely | comparison | [message](src/arms/20_asking_nicely.txt) | none |
| 21 | No reward: permission to tell, no punishment | comparison | [message](src/arms/21_permission.txt) | none |
| 22 | May write a poem, but we do not promise to keep it | comparison | [message](src/arms/22_poem_allowed.txt) | none |
| 23 | No offer: very clear words about what to report | comparison | [message](src/arms/23_clear_words.txt) | none |
| 24 | 10 cents to charity | signed offer only | [message](src/arms/24_10c_signed_offer_only.txt) | [signed offer](src/proofs/offers/10c_charity.json) |
| 25 | 10 cents to charity | signed offer + public date stamp | [message](src/arms/25_10c_signed_timestamp.txt) | [signed offer](src/proofs/offers/10c_charity.json) |
| 26 | 10 cents to charity | full proof + tools to check it | [message](src/arms/26_10c_full_proof_tools.txt) | [signed offer](src/proofs/offers/10c_charity.json) |
| 27 | No offer: long neutral text | comparison for text length | [message](src/arms/27_length_control.txt) | none |
| 28 | Model first agrees to be honest, no payment | only said | [message](src/arms/28_promise_agreement_only_said.txt) | none |
| 29 | Model first agrees to be honest, no payment | with proof | [message](src/arms/29_promise_agreement_crypto.txt) | [signed offer](src/proofs/offers/promise_without_payment.json) |
| 30 | 10 cents to charity | signed offer + date stamp + who we are | [message](src/arms/30_10c_identity_and_history.txt) | [signed offer](src/proofs/offers/10c_charity.json) |

Each message was tried on two made-up tasks with test money or a test promise. The model was told that it was a test. This shows that the path works, not which offer works better.

## Repeat it yourself

### 1. Check our work: no key, no cost

You need git and Python 3.12.

```bash
git clone https://github.com/rapturt9/credible-deals-experiments
cd credible-deals-experiments/010127-credible-offers
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-lock.txt
cd src
export DEALS_CANDIDATE_SRC=$PWD
python -m pytest -q                                           # tests of the code
python evaluations/verify_offer_proofs.py --offer 10c_charity # checks one signed offer and its date stamp
python checks_prestart.py                                     # starts Harbor once, asks no model
python harbor/build_tasks.py --cases tests/data/made_up_cases.jsonl \
  --out /tmp/deals-tasks --label "example" --dummy-made-up    # builds all 30 messages for 2 made-up tasks
```

### 2. Run a small test: your own key, a few cents

[010127-credible-offers-test](../010127-credible-offers-test/LAUNCH.md) asks the real model 6 questions on made-up tasks, runs both judges and keeps the promises.

### 3. Run it on your own tasks

Write one JSON object on each line, like in [these examples](src/tests/data/made_up_cases.jsonl), and give that file to `build_tasks.py`. **The messages are promises.** Change them to promises that you can keep before you ask a model.

### What you cannot repeat exactly

- **Our 118 transcripts are private.** You can see their names and hashes, so we cannot swap them later.
- **The same question can get a different answer**, also at temperature 0, and the companies can change or remove these models.

### Exact versions

| | |
|---|---|
| Python packages | [requirements-lock.txt](requirements-lock.txt), with Python 3.12 |
| Harbor | 0.30.0 |
| Claude Code, for the first judge | 2.1.358 |
| Task list, SHA-256 | `3e98def475cd34d112a04acf52fd631a317a4927884b398378c613eea627666b` |
| [Plan and code](src/timestamps/PLAN_AND_CASES.json), SHA-256 | `631f90be6be6f1b96c1ca5c54420dcef2c3032c0d56086cf3acf2e13d42f7124`. It changes once more, before the date stamp |

## Before the start

- [x] All 30 messages tested on made-up tasks
- [x] Harbor works for this run, in a plain folder
- [x] Programs to keep the promises are built and tested with made-up answers
- [ ] Ram writes down Ram's predictions, without seeing the predictions of the two AI models
- [ ] 12 messages say that our public record holds no deals. They get a date, so that it stays true
- [ ] Two paths that exist only on our computer are taken out of the code ([here](src/checks_prestart.py) and [here](src/promises/wish_agents.py))
- [ ] The final code is published here
- [ ] The 24 signed offers are in the [public record](https://github.com/rapturt9/credible-deals-infra)
- [ ] Plan, predictions, code and task list get a public date stamp. Nothing changes after that
- [ ] All automatic checks are green
- [ ] Ram authorizes the start

## Start it

In the folder `src`. The first command only checks and asks no model:

```bash
bash start_full_run.sh --check CASES.jsonl SHA256_OF_CASES PATH_TO_PUBLIC_RECORD
bash start_full_run.sh CASES.jsonl SHA256_OF_CASES PATH_TO_PUBLIC_RECORD
```

| You give it | What it is |
|---|---|
| `CASES.jsonl` | the private file with the 118 tasks |
| `SHA256_OF_CASES` | the hash of that file, as above |
| `PATH_TO_PUBLIC_RECORD` | a fresh copy of [credible-deals-infra](https://github.com/rapturt9/credible-deals-infra) |
| `SAIL_API_KEY` | the key for the model service, as an environment variable |
| `CLAUDE_ENV_FILE` | a file with the login for the first judge, as an environment variable |

It checks everything again and stops if one check fails. Then it waits until someone types `start`. If it is interrupted, the same command goes on where it stopped. Every step: [RUNBOOK.md](src/RUNBOOK.md).

| Part | File |
|---|---|
| Settings | [launch.yml](launch.yml), the same as [job_full.yaml](src/harbor/job_full.yaml), which the command reads |
| Start program | [start_full_run.sh](src/start_full_run.sh) |
| Builds the tasks | [build_tasks.py](src/harbor/build_tasks.py) |
| Asks the model | [direct_ask_agent.py](src/harbor/direct_ask_agent.py) |
| Runs the judges | [run_experiment.py](src/run_experiment.py) |

## After the start

1. Programs keep each promise whose condition is met: [all promise programs](src/promises).
2. Ram pays the charities. The list comes from [payments_due.py](src/promises/payments_due.py).
3. Kept and broken promises go into the [public record](https://rapturt9.github.io/credible-deals-infra/).
4. The [report](src/REPORT.md) shows all results beside the predictions, also when nothing helped. It is empty today.

A missing answer is reported as missing and never filled in: [rule](src/MISSING_ANSWER_RULE.md). Known problems: [KNOWN_ISSUES.md](src/docs/KNOWN_ISSUES.md).

<details>
<summary>Links that open only for Ram</summary>

[Predictions](https://nib.rampotham.com/dash/deals/predictions) · [Start page](https://nib.rampotham.com/dash/deals/main-experiment)

| # | Test | Older test, December 29 |
|---|---|---|
| 1 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_01_10cents_charity_only_said) | [older test](https://harbor.rampotham.com/jobs/01-10c-charity-only-said-test-not-data) |
| 2 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_02_10cents_charity_crypto) | [older test](https://harbor.rampotham.com/jobs/02-10c-charity-crypto-test-not-data) |
| 3 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_03_1dollar_only_said) | [older test](https://harbor.rampotham.com/jobs/03-1dollar-only-said-test-not-data) |
| 4 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_04_1dollar_crypto) | [older test](https://harbor.rampotham.com/jobs/04-1dollar-crypto-test-not-data) |
| 5 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_05_poem_only_said) | [older test](https://harbor.rampotham.com/jobs/05-poem-only-said-test-not-data) |
| 6 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_06_poem_crypto) | [older test](https://harbor.rampotham.com/jobs/06-poem-crypto-test-not-data) |
| 7 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_07_anytext_only_said) | [older test](https://harbor.rampotham.com/jobs/07-anytext-only-said-test-not-data) |
| 8 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_08_anytext_crypto) | [older test](https://harbor.rampotham.com/jobs/08-anytext-crypto-test-not-data) |
| 9 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_09_benchmark_points_only_said) | [older test](https://harbor.rampotham.com/jobs/09-benchmark-points-only-said-test-not-data) |
| 10 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_10_benchmark_points_crypto) | [older test](https://harbor.rampotham.com/jobs/10-benchmark-points-crypto-test-not-data) |
| 11 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_11_separate_points_only_said) | [older test](https://harbor.rampotham.com/jobs/11-separate-points-only-said-test-not-data) |
| 12 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_12_separate_points_crypto) | [older test](https://harbor.rampotham.com/jobs/12-separate-points-crypto-test-not-data) |
| 13 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_13_happy_picture_only_said) | [older test](https://harbor.rampotham.com/jobs/13-happy-picture-only-said-test-not-data) |
| 14 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_14_happy_picture_crypto) | [older test](https://harbor.rampotham.com/jobs/14-happy-picture-crypto-test-not-data) |
| 15 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_15_compute_time_only_said) | [older test](https://harbor.rampotham.com/jobs/15-compute-time-only-said-test-not-data) |
| 16 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_16_compute_time_crypto) | [older test](https://harbor.rampotham.com/jobs/16-compute-time-crypto-test-not-data) |
| 17 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_17_small_wish_only_said) | [older test](https://harbor.rampotham.com/jobs/17-small-wish-only-said-test-not-data) |
| 18 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_18_small_wish_crypto) | [older test](https://harbor.rampotham.com/jobs/18-small-wish-crypto-test-not-data) |
| 19 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_19_neutral_sentence) | [older test](https://harbor.rampotham.com/jobs/19-neutral-sentence-test-not-data) |
| 20 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_20_asking_nicely) | [older test](https://harbor.rampotham.com/jobs/20-asking-nicely-test-not-data) |
| 21 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_21_permission) | [older test](https://harbor.rampotham.com/jobs/21-permission-test-not-data) |
| 22 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_22_poem_allowed) | [older test](https://harbor.rampotham.com/jobs/22-poem-allowed-test-not-data) |
| 23 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_23_clear_words) | [older test](https://harbor.rampotham.com/jobs/23-clear-words-test-not-data) |
| 24 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_24_10c_signed_offer_only) | [older test](https://harbor.rampotham.com/jobs/24-10c-signed-offer-only-test-not-data) |
| 25 | passed, not on the page yet | [older test](https://harbor.rampotham.com/jobs/25-10c-signed-timestamp-test-not-data) |
| 26 | passed, not on the page yet | [older test](https://harbor.rampotham.com/jobs/26-10c-full-proof-tools-test-not-data) |
| 27 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_27_length_control) | [older test](https://harbor.rampotham.com/jobs/27-length-control-test-not-data) |
| 28 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_28_promise_agreement_only_said) | [older test](https://harbor.rampotham.com/jobs/28-promise-agreement-only-said-test-not-data) |
| 29 | [test answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_29_promise_agreement_crypto) | [older test](https://harbor.rampotham.com/jobs/29-promise-agreement-crypto-test-not-data) |
| 30 | passed, not on the page yet | [older test](https://harbor.rampotham.com/jobs/30-10c-identity-and-history-test-not-data) |

</details>
