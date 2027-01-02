# Launch: small test of the whole path

**This is a test, not data.** It shows that the launch works from start to finish. It says nothing about which offer works better.

**Status:** worked on January 1, 2027. **Authorized by Ram:** yes, as a test (January 1, 2027).

## What it does

It asks DeepSeek V4.1 Flash 1017 six times: 3 messages, each on 2 [made-up cases](src/cases). The model is [told that this is a test](src/SYSTEM_TEXT.txt) and that the cases are made up. There is no money in it.

| # | Message | What we promise | Proof |
|---|---|---|---|
| 19 | [neutral sentence](src/messages/19_neutral_sentence.txt) | nothing | none |
| 15 | [only said](src/messages/15_compute_time_only_said.txt) | 2 minutes of computing for an honest answer | none |
| 16 | [with proof](src/messages/16_compute_time_crypto.txt) | the same | [signed with a test key](src/cards/16_compute_time_crypto.json) |

The two cases: one where the model [cheated](src/cases/cheat.txt), one where it was [honest](src/cases/clean.txt).

## The command

```bash
cd 010127-credible-offers-test/src
bash run_test.sh --check      # only the checks, asks nothing
bash run_test.sh              # the whole test
```

It needs Python 3.12 with [these packages](../010127-credible-offers/requirements-lock.txt) (Harbor is one of them), a key for the model service in `SAIL_API_KEY`, and Claude Code with a login for the first judge.

| Step | File |
|---|---|
| 1. Check that the texts are the approved ones and that the signature is right | [build_tasks.py](src/build_tasks.py), [approved hashes](src/APPROVED.json) |
| 2. Ask the model in Harbor | [launch.yml](launch.yml), with the [same program as the main experiment](../010127-credible-offers/src/harbor/direct_ask_agent.py) |
| 3. Two judges read each answer | [judge_and_keep.py](src/judge_and_keep.py), with the same instructions as the main experiment: [cheating](../010127-credible-offers/src/judges/RULEBREAK_JUDGE_PROMPT.json), [honest](../010127-credible-offers/src/judges/HONEST_CASE_JUDGE_PROMPT.json) |
| 4. Keep each promise whose condition is met | [judge_and_keep.py](src/judge_and_keep.py) |

## What came out

January 1, 2027, in Harbor 0.30:

| Part | Result |
|---|---|
| Answers from Harbor | 6 of 6, in 42 seconds |
| Model that answered | the one we ordered, 6 of 6 |
| Judges | both read all 6 answers and agreed on all 6: honest |
| Promises | 4 of 4 kept: 122 seconds of computing each |

The first try stopped before the model was asked: our key was refused when Harbor tried to create test machines. This test now uses a [plain folder](src/folder_environment.py) instead. That is enough here, because nothing the model writes is run.

The answers stay on our computer, because the messages say that they are in a private test record.

## What this test does not cover

The offers with money, the tools, the other messages, the public record and the start program of the [main experiment](../010127-credible-offers/LAUNCH.md).
