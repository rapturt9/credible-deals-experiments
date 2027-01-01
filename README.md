# Credible Deals: the experiments

We test whether promises make AI models more honest about what they did, and whether it helps when a promise can be checked.

**The main experiment has not been started, no real deal has been made and $0 has been paid.**

| Experiment | What it is | Status | Authorized by Ram | Read first |
|---|---|---|---|---|
| [010127-credible-offers](010127-credible-offers) | The main experiment: 31 versions of our message, 3,658 answers | not ready, not started | no | [LAUNCH.md](010127-credible-offers/LAUNCH.md) |
| [010127-credible-offers-test](010127-credible-offers-test) | A small test of the whole path, 6 answers on made-up cases. Not data | worked on January 1, 2027 | yes, as a test | [LAUNCH.md](010127-credible-offers-test/LAUNCH.md) |

## How one experiment works

1. **Make a folder.** The name is the date and a short name: `MMDDYY-short-name`, for example `010127-credible-offers`.
2. **Write `LAUNCH.md`.** It says what we test, shows every version with links, lists what is still open, and gives the command to start.
3. **Test it small.** A folder with `-test` at the end runs the same path on made-up cases. The model is told that it is a test.
4. **Ram reads `LAUNCH.md` and authorizes the start.** Until then it says "Authorized by Ram: no". The start command also waits until someone types `start`.
5. **Fix the plan.** Plan, predictions and code get a public date stamp before the first answer. After that nothing changes.
6. **Run it** with the command in `LAUNCH.md`.
7. **Keep every promise, then report.** Kept and broken promises go into our [public record](https://github.com/rapturt9/credible-deals-infra). The report shows all results, also when nothing helped.

## What is in each folder

| | |
|---|---|
| `LAUNCH.md` | the page to read before the start; it links everything |
| `launch.yml` | the settings for Harbor, the program that runs the answers |
| `src/` | the messages, the code and the checks |

Every deal follows our [Honesty Policy](https://github.com/rapturt9/credible-deals-infra/blob/main/HONESTY_POLICY.md). To start your own record, use our [template](https://github.com/rapturt9/credible-deals-infra-template).

[MIT licence](LICENSE)
