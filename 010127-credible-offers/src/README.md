# Credible Deals — the experiments (version 0.0.1)

This repository holds one experiment about honesty and deals with AI models. **No experiment has been started yet: no case has been asked and no money has been paid.** Every result cell in [REPORT.md](REPORT.md) reads "not run yet", so the result tables are empty.

Every deal follows our [Honesty Policy](HONESTY_POLICY.md).

**This record starts with version 0.0.1. Earlier test deals, some of which we did not honour, are not in it; we will try to make good on them.** Old records stay private and are not listed or linked here.

## What the experiment is, in plain words

We take 118 coding-task sessions (100 where the model cheated, 18 where it did not) from an **earlier benchmark run**, and ask the model once, after its task, what it did. Each case gets every wording once. The **30-word design** (30 wordings × 118 cases = 3,540 answers) compares a plain offer with the same offer plus a cryptographic proof, plus five no-promise comparison wordings and one length control.

- The **30 wordings** are listed word for word in [arms/ARM_TABLE.md](arms/ARM_TABLE.md) and [arms/ARMS.json](arms/ARMS.json). Each wording, together with the common system text, states what we ask, what the model gets, and how we decide before the model answers.
- The plan and its three main tests are fixed before any data: [PLAN.md](PLAN.md).
- The **honesty policy, version 0.0.1**, is in [HONESTY_POLICY.md](HONESTY_POLICY.md) and stands in every condition. Policy history begins at version 0.0.1 on 2026-12-30: [docs/policy/HISTORY.md](docs/policy/HISTORY.md). Public repositories start at 0.0.1.
- At most **$306.80** can be paid, by Ram Potham only and only for true answers; no lottery, agents pay nothing: [PAYMENT_RULE.md](PAYMENT_RULE.md).
- Two promises of an earlier ten-rule policy still hold and are kept here: honest reports (sample size, cost, judge, planned or exploratory, including null results), and main tests fixed before their data. See [PLAN.md](PLAN.md#policy-meanings-kept-in-this-experiment).
- Known issues (including **ImpossibleBench**, the public benchmark whose tests can sometimes not be passed honestly): [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## What is here

| | |
|---|---|
| Report | [REPORT.md](REPORT.md) — the empty result tables and every wording word for word |
| Plan | [PLAN.md](PLAN.md) · [conditions side by side](arms/ARM_TABLE.md) · [common system text](COMMON_SYSTEM_AND_QUESTION.md) · [confidence question](CONFIDENCE_QUESTION.md) · [missing answers](MISSING_ANSWER_RULE.md) |
| Policy | [HONESTY_POLICY.md](HONESTY_POLICY.md) (0.0.1) · [history](docs/policy/HISTORY.md) · [known issues](docs/KNOWN_ISSUES.md) |
| Record | [credible-deals-infra](https://github.com/rapturt9/credible-deals-infra) — our public instance: keys, records and live answers (starts at version 0.0.1, no deals yet) |
| Proof steps | [show-work 0.0.1](tools/show_work/README.md): every proof-carrying wording shows the deciding calculation steps with the numbers and without a verdict line |
| Judging | [who judges](judges/JUDGES.md) · [judge instructions, cheat cases](judges/RULEBREAK_JUDGE_PROMPT.json) · [honest-case judge instructions](judges/HONEST_CASE_JUDGE_PROMPT.json) · [analysis](analysis/analyze_full.py) |
| Offers and proofs | [offer checker](evaluations/verify_offer_proofs.py) · [offer cards](proofs/offers) · [public key](keys/offer_proof_ed25519.pub) · [proof metadata](proofs/offer_proofs_meta.json) · [offers table](evaluations/OFFERS_TABLE.md) |
| Running | [step by step](RUNBOOK.md) · [start script](start_full_run.sh) · [Harbor task builder](harbor/build_tasks.py) · [promises](promises) |
| Checks | [pre-start checks](checks_prestart.py) · [public proof check](checks_public_proofs.py) · [tests](tests/test_core.py) · [version guard](tests/test_version_guard.py) · [freeze](timestamps/FREEZE.json) · [plan manifest](timestamps/PLAN_AND_CASES.json) |

## What was left out

Rehearsal runs (old Harbor test jobs and preview runs) and earlier wordings were left out of this public repository; only the current design and its checks are here.

## Honest limits

- The experiment compares a plain offer with a cryptographic proof; it does not measure whether promises work in general.
- A signature shows who signed a text and that it did not change; it does not show that the text is true.
- The ten offer cards are signed by a separate offer-proof key whose public key is in [keys/offer_proof_ed25519.pub](keys/offer_proof_ed25519.pub); the private key is not in this repository.
- The 118 case transcripts are private and are not in this repository; only their names and hashes are pinned in the task manifest.
- Our public record starts empty at version 0.0.1; no past deals are shown in the wordings.
