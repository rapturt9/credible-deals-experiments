# show-work 0.0.1 (bundled for the Deals experiment)

Bundled copy of the show-work 0.0.1 CLI used to generate the deciding calculation
steps in every proof-carrying wording of the Deals experiment.

- CLI: `tools/show-work <hash|ed25519|chain|ots|wrapper|helper-cert> ... [--size 1|2|3] [--json] [--plain-script]`
- Sizes: 1 = one-line verdict (NOT used in the experiment), 2 = few deciding steps,
  3 = full numbered calculation (what goes in, rule, what comes out).
- In the Deals experiment (2026-12-29): every proof-carrying wording shows the
  sanitized size-3 **deciding calculation steps with the numbers and WITHOUT any
  verdict line** (no TRUE/FALSE/VALID/INVALID, no Overall/RESULT/verdict). The
  verdict-only form is not used anywhere in the experiment.
- Sanitizer: same as show_work_test `run_additional.py:sanitize_steps` (drops the
  headline and `[6] Overall`, turns `equation holds -> VALID` into `equation holds`,
  drops any remaining verdict token or summary line).
- The 40 show-work test cases were made up (20 real offer card / synthetic made-up
  proofs and 20 one-change falsified copies), one answer each; they are not the
  118 experiment cases. No real case was asked.
- Bundled unchanged with this version statement; no internal paths.
