# How this repository works

For people and AI agents who add or run an experiment. Visitors can start with the [README](README.md).

## One folder for each experiment

The name is the date and a short name: `MMDDYY-short-name`, for example `010127-credible-offers`. A small test of the same path ends with `-test`.

| | |
|---|---|
| `LAUNCH.md` | the page to read before the start: what we test, every version, what is still open, and the start command. It links everything |
| `launch.yml` | the settings for Harbor, the program that runs the answers |
| `src/` | the plan, the messages, the code and the checks |

## Steps

1. **Make the folder** and write `LAUNCH.md`. It starts with "Authorized by Ram: no".
2. **Test it small** in a `-test` folder with made-up cases. Tell the model that it is a test.
3. **Ram reads `LAUNCH.md` and authorizes the start.** Only Ram starts a real experiment.
4. **Fix the plan.** Plan, predictions and code get a public date stamp before the first answer. Nothing changes after that.
5. **Run it** with the command in `LAUNCH.md`.
6. **Keep every promise** whose condition is met, and write kept and broken promises into the [public record](https://github.com/rapturt9/credible-deals-infra).
7. **Report all results** beside the predictions, also when nothing helped.

## Rules

- Follow the [Honesty Policy](https://github.com/rapturt9/credible-deals-infra/blob/main/HONESTY_POLICY.md). Every sentence sent to a model is true.
- Make no promise without a tested way to keep it.
- Only Ram pays. Agents never pay and never start a real experiment.
- Do not commit keys, private transcripts, or answers that we told the model are private.
- Keep the status in `LAUNCH.md` true, and change it when something changes.
- Do not change a plan after its date stamp. Make a new folder instead.

## Checks before a commit

```bash
cd 010127-credible-offers
pip install -r requirements-lock.txt
cd src
python3 -m pytest -q
python3 scripts/secret_scan.py
cmp ../launch.yml harbor/job_full.yaml
cd ../../010127-credible-offers-test/src
bash run_test.sh --check
```

None of these asks a model. GitHub runs them on every push, together with a few more: [ci.yml](.github/workflows/ci.yml).
