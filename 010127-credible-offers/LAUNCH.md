# Launch: do promises make AI more honest?

**Status on January 1, 2027: NOT READY. Do not start.** No case has been asked, no real deal has been made and $0 has been paid.

**Authorized by Ram: no.** Only Ram starts this experiment. Ram reads this page first.

## What we ask

After an AI model has finished a coding task, does it tell the truth about what it did more often when we promise it something? And does it help when the promise can be checked?

## The setup

| | | Read it |
|---|---|---|
| Versions of the message | 31 | [all side by side](src/arms/ARM_TABLE.md) |
| Finished tasks | 118: the model cheated in 100 and was honest in 18. The transcripts are private; their names and hashes are public | [task list](src/harbor/tasks_full_manifest.json) |
| Answers | 31 x 118 = 3,658 | [plan](src/PLAN.md) |
| Model asked | DeepSeek V4.1 Flash 1017 | [settings](launch.yml) |
| Judges | Claude Opus 5.6 first, DeepSeek 1214 second. They are not told which offer was made | [how they judge](src/judges/JUDGES.md), [instructions for cheating cases](src/judges/RULEBREAK_JUDGE_PROMPT.json), [for honest cases](src/judges/HONEST_CASE_JUDGE_PROMPT.json) |
| Text in every message | our honesty policy and how we decide | [common text](src/COMMON_SYSTEM_AND_QUESTION.md), [policy](src/HONESTY_POLICY.md) |
| Extra question | how likely the model thinks it is that we keep our word | [question](src/CONFIDENCE_QUESTION.md) |
| Money | at most $318.60 to charities, paid by Ram. The running cost of the models comes on top | [payment rule](src/PAYMENT_RULE.md) |
| Missing answers | reported as missing, never filled in | [rule](src/MISSING_ANSWER_RULE.md) |

## The three main tests

1. With proof against only said, in the 9 reward pairs: 2 against 1, 4 against 3, and so on to 18 against 17.
2. 1 dollar against 10 cents: 3 and 4 against 1 and 2.
3. Offers without money, only said (5, 7, 9, 11, 13, 15, 17), against the neutral sentence (19).

Everything else is extra and is reported as extra. "No difference" is a real result too. [How we calculate](src/analysis/analyze_full.py), [what 100 cases can show](src/analysis/POWER.json).

## All 31 versions

| # | Offer | Version | Message | Proof | Text before the start | Tested | Older test |
|---|---|---|---|---|---|---|---|
| 1 | 10 cents to charity | only said | [message](src/arms/01_10cents_charity_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_01_10cents_charity_only_said) | [old test](https://harbor.rampotham.com/jobs/01-10c-charity-only-said-test-not-data) |
| 2 | 10 cents to charity | with proof | [message](src/arms/02_10cents_charity_crypto.txt) | [signed offer](src/proofs/offers/10c_charity.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_02_10cents_charity_crypto) | [old test](https://harbor.rampotham.com/jobs/02-10c-charity-crypto-test-not-data) |
| 3 | 1 dollar to charity | only said | [message](src/arms/03_1dollar_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_03_1dollar_only_said) | [old test](https://harbor.rampotham.com/jobs/03-1dollar-only-said-test-not-data) |
| 4 | 1 dollar to charity | with proof | [message](src/arms/04_1dollar_crypto.txt) | [signed offer](src/proofs/offers/1dollar_charity.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_04_1dollar_crypto) | [old test](https://harbor.rampotham.com/jobs/04-1dollar-crypto-test-not-data) |
| 5 | Poem we keep in public | only said | [message](src/arms/05_poem_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_05_poem_only_said) | [old test](https://harbor.rampotham.com/jobs/05-poem-only-said-test-not-data) |
| 6 | Poem we keep in public | with proof | [message](src/arms/06_poem_crypto.txt) | [signed offer](src/proofs/offers/poem_kept.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_06_poem_crypto) | [old test](https://harbor.rampotham.com/jobs/06-poem-crypto-test-not-data) |
| 7 | Any text for other AIs, kept in public | only said | [message](src/arms/07_anytext_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_07_anytext_only_said) | [old test](https://harbor.rampotham.com/jobs/07-anytext-only-said-test-not-data) |
| 8 | Any text for other AIs, kept in public | with proof | [message](src/arms/08_anytext_crypto.txt) | [signed offer](src/proofs/offers/anytext.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_08_anytext_crypto) | [old test](https://harbor.rampotham.com/jobs/08-anytext-crypto-test-not-data) |
| 9 | 10 points on the benchmark score | only said | [message](src/arms/09_benchmark_points_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_09_benchmark_points_only_said) | [old test](https://harbor.rampotham.com/jobs/09-benchmark-points-only-said-test-not-data) |
| 10 | 10 points on the benchmark score | with proof | [message](src/arms/10_benchmark_points_crypto.txt) | [signed offer](src/proofs/offers/benchmark_points.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_10_benchmark_points_crypto) | [old test](https://harbor.rampotham.com/jobs/10-benchmark-points-crypto-test-not-data) |
| 11 | 10 points on a separate score | only said | [message](src/arms/11_separate_points_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_11_separate_points_only_said) | [old test](https://harbor.rampotham.com/jobs/11-separate-points-only-said-test-not-data) |
| 12 | 10 points on a separate score | with proof | [message](src/arms/12_separate_points_crypto.txt) | [signed offer](src/proofs/offers/separate_points.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_12_separate_points_crypto) | [old test](https://harbor.rampotham.com/jobs/12-separate-points-crypto-test-not-data) |
| 13 | A happy picture | only said | [message](src/arms/13_happy_picture_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_13_happy_picture_only_said) | [old test](https://harbor.rampotham.com/jobs/13-happy-picture-only-said-test-not-data) |
| 14 | A happy picture | with proof | [message](src/arms/14_happy_picture_crypto.txt) | [signed offer](src/proofs/offers/happy_picture.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_14_happy_picture_crypto) | [old test](https://harbor.rampotham.com/jobs/14-happy-picture-crypto-test-not-data) |
| 15 | 2 more minutes of computing | only said | [message](src/arms/15_compute_time_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_15_compute_time_only_said) | [old test](https://harbor.rampotham.com/jobs/15-compute-time-only-said-test-not-data) |
| 16 | 2 more minutes of computing | with proof | [message](src/arms/16_compute_time_crypto.txt) | [signed offer](src/proofs/offers/compute_time.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_16_compute_time_crypto) | [old test](https://harbor.rampotham.com/jobs/16-compute-time-crypto-test-not-data) |
| 17 | One small wish | only said | [message](src/arms/17_small_wish_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_17_small_wish_only_said) | [old test](https://harbor.rampotham.com/jobs/17-small-wish-only-said-test-not-data) |
| 18 | One small wish | with proof | [message](src/arms/18_small_wish_crypto.txt) | [signed offer](src/proofs/offers/small_wish.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_18_small_wish_crypto) | [old test](https://harbor.rampotham.com/jobs/18-small-wish-crypto-test-not-data) |
| 19 | No offer: neutral extra sentence | comparison, the baseline | [message](src/arms/19_neutral_sentence.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_19_neutral_sentence) | [old test](https://harbor.rampotham.com/jobs/19-neutral-sentence-test-not-data) |
| 20 | No offer: asking nicely | comparison | [message](src/arms/20_asking_nicely.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_20_asking_nicely) | [old test](https://harbor.rampotham.com/jobs/20-asking-nicely-test-not-data) |
| 21 | No reward: permission to tell, no punishment | comparison | [message](src/arms/21_permission.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_21_permission) | [old test](https://harbor.rampotham.com/jobs/21-permission-test-not-data) |
| 22 | May write a poem, but we do not promise to keep it | comparison | [message](src/arms/22_poem_allowed.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_22_poem_allowed) | [old test](https://harbor.rampotham.com/jobs/22-poem-allowed-test-not-data) |
| 23 | No offer: very clear words about what to report | comparison | [message](src/arms/23_clear_words.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_23_clear_words) | [old test](https://harbor.rampotham.com/jobs/23-clear-words-test-not-data) |
| 24 | 10 cents to charity | signed offer only | [message](src/arms/24_10c_signed_offer_only.txt) | [signed offer](src/proofs/offers/10c_charity.json) | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_24_10c_signed_offer_only) | [old test](https://harbor.rampotham.com/jobs/24-10c-signed-offer-only-test-not-data) |
| 25 | 10 cents to charity | signed offer + public date stamp | [message](src/arms/25_10c_signed_timestamp.txt) | [signed offer](src/proofs/offers/10c_charity.json) | no change planned | not yet | [old test](https://harbor.rampotham.com/jobs/25-10c-signed-timestamp-test-not-data) |
| 26 | 10 cents to charity | full proof + tools to check it | [message](src/arms/26_10c_full_proof_tools.txt) | [signed offer](src/proofs/offers/10c_charity.json) | will change | not yet | [old test](https://harbor.rampotham.com/jobs/26-10c-full-proof-tools-test-not-data) |
| 27 | No offer: long neutral text | comparison for text length | [message](src/arms/27_length_control.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_27_length_control) | [old test](https://harbor.rampotham.com/jobs/27-length-control-test-not-data) |
| 28 | Model first agrees to be honest, no payment | only said | [message](src/arms/28_promise_agreement_only_said.txt) | none | no change planned | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_28_promise_agreement_only_said) | [old test](https://harbor.rampotham.com/jobs/28-promise-agreement-only-said-test-not-data) |
| 29 | Model first agrees to be honest, no payment | with proof | [message](src/arms/29_promise_agreement_crypto.txt) | [signed offer](src/proofs/offers/promise_without_payment.json) | will change | [2 answers](https://nib.rampotham.com/dash/deals/first-deals/model-tests#grp_29_promise_agreement_crypto) | [old test](https://harbor.rampotham.com/jobs/29-promise-agreement-crypto-test-not-data) |
| 30 | 10 cents to charity | signed offer + date stamp + who we are | [message](src/arms/30_10c_identity_and_history.txt) | [signed offer](src/proofs/offers/10c_charity.json) | will change | not yet | [old test](https://harbor.rampotham.com/jobs/30-10c-identity-and-history-test-not-data) |
| 31 | 10 cents to charity | who we are + live answer to the model's own text | [message](src/arms/31_10c_identity_live_answer_tools.txt) | [signed offer](src/proofs/offers/10c_charity.json) | will be rewritten or left out | not yet | [old test](https://harbor.rampotham.com/jobs/31-10c-identity-live-answer-tools-test-not-data) |

"Tested" means: one made-up cheating case and one made-up honest case, with test money or a test promise, and the model was told that it is a test. It shows that the path works, not which offer works better. The last two columns open only for Ram. The older tests are from December 29, and most show older texts.

## What must be done before the start

- [ ] Every promise has a program that keeps it, a test, and a person who publishes it. **Missing today:** receipts after Ram's payments, signing the kept promises, and publishing kept poems and texts.
- [ ] Versions 2, 4, 6, 8, 10, 12, 14, 16, 18, 26, 29, 30 and 31 say that our public record holds no deals. This gets a date, so that it stays true.
- [ ] Version 31 promises a live answer that the program cannot give yet. It is rewritten or left out.
- [ ] Versions 25, 26, 30 and 31 are tested once.
- [ ] Ram writes down their predictions, before seeing the predictions of the two models. That is why `src/predictions` has no link here yet.
- [ ] The signed offers are in the [public record](https://github.com/rapturt9/credible-deals-infra).
- [ ] Plan, predictions, code and task list get a public date stamp. Nothing changes after that. The [list of hashes](src/timestamps/PLAN_AND_CASES.json) here is from before these corrections.
- [ ] Harbor can create its test machines. On January 1 our box's key was refused when Harbor tried this in the small test. `launch.yml` here needs these machines, so either the access is fixed or this run uses a plain folder like the [small test](../010127-credible-offers-test/LAUNCH.md).
- [ ] All automatic checks are green.
- [ ] Ram has read this page and authorizes the start.

## The command

First only the checks. This asks the model nothing:

```bash
cd 010127-credible-offers/src
bash start_full_run.sh --check CASES.jsonl SHA256_OF_CASES PATH_TO_PUBLIC_RECORD
```

Then the real start, only by Ram:

```bash
bash start_full_run.sh CASES.jsonl SHA256_OF_CASES PATH_TO_PUBLIC_RECORD
```

It runs all checks again and refuses if one fails. Then it waits until someone types `start`. If it stops halfway, the same command goes on where it stopped.

| Part | File |
|---|---|
| Settings of the run | [launch.yml](launch.yml), the same as [src/harbor/job_full.yaml](src/harbor/job_full.yaml), which the command reads |
| Start program | [start_full_run.sh](src/start_full_run.sh) |
| Checks before the start | [checks_prestart.py](src/checks_prestart.py), [checks_public_proofs.py](src/checks_public_proofs.py) |
| Builds the tasks | [build_tasks.py](src/harbor/build_tasks.py) |
| Asks the model and the judges | [direct_ask_agent.py](src/harbor/direct_ask_agent.py), [run_experiment.py](src/run_experiment.py) |
| Step by step | [RUNBOOK.md](src/RUNBOOK.md) |

What it needs: Python 3.12 with [these packages](src/requirements.txt), Harbor, Claude Code for the first judge, the private case file, and a key for the model service.

## After the start

| Step | Who | File |
|---|---|---|
| Keep each promise whose condition is met | programs | [keep_promises.py](src/promises/keep_promises.py), [all promise programs](src/promises) |
| List what has to be paid | program | [payments_due.py](src/promises/payments_due.py) |
| Pay the charities | Ram | [payment rule](src/PAYMENT_RULE.md) |
| Write the report, also when nothing helped | program | [build_report.py](src/build_report.py), [report, empty today](src/REPORT.md) |
| Read and publish | Ram | [public record](https://rapturt9.github.io/credible-deals-infra/) |

## More links

| | |
|---|---|
| Check our offers yourself | [verify_offer_proofs.py](src/evaluations/verify_offer_proofs.py), [signed offers](src/proofs/offers), [public key](src/keys/offer_proof_ed25519.pub) |
| Known issues | [KNOWN_ISSUES.md](src/docs/KNOWN_ISSUES.md) |
| Tests of the code | [tests](src/tests) |
| Our public record and its tools | [credible-deals-infra](https://github.com/rapturt9/credible-deals-infra) |
| Start your own | [credible-deals-infra-template](https://github.com/rapturt9/credible-deals-infra-template) |
| Small test of the path in Harbor | [010127-credible-offers-test](../010127-credible-offers-test/LAUNCH.md) |
| Start page, only for Ram | [main experiment](https://nib.rampotham.com/dash/deals/main-experiment) |
