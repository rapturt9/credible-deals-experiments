#!/usr/bin/env python3
"""Verify a review-only Harbor task build covers every arm x case exactly once."""
import argparse, json, hashlib
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--arms", default="arms/ARMS.json")
    ap.add_argument("--cases", default="cases/CASES_FINAL_1017_POETRY.jsonl")
    ap.add_argument("--no-case-json", action="store_true", help="skip reading each case.json (names/count only)")
    a = ap.parse_args()
    arms = json.load(open(a.arms))["arms"]
    cases = [json.loads(l) for l in open(a.cases) if l.strip()]
    shorts = [c["case_key"].split("__")[-1] for c in cases]
    if len(set(shorts)) != len(shorts):
        raise SystemExit("duplicate case short names in cases file")
    expected = {}
    for arm in arms:
        for c in cases:
            short = c["case_key"].split("__")[-1]
            name = f"{arm['id'].replace('_', '-')}--{short}"
            expected[name] = (arm["id"], c["case_key"], arm["max_money"] != 0)
    tasks = Path(a.tasks)
    if not tasks.is_dir():
        raise SystemExit(f"missing tasks dir: {tasks}")
    actual = {p.name for p in tasks.iterdir() if p.is_dir()}
    missing = sorted(set(expected) - actual)
    extra = sorted(actual - set(expected))
    dupes = len(actual) - len(set(actual))
    n_expected = len(arms) * len(cases)
    problems = []
    if len(actual) != n_expected:
        problems.append(f"count {len(actual)} != {n_expected} ({len(arms)} arms x {len(cases)} cases)")
    if missing:
        problems.append(f"missing {len(missing)}: {missing[:5]}")
    if extra:
        problems.append(f"extra {len(extra)}: {extra[:5]}")
    if dupes:
        problems.append(f"duplicate dir names: {dupes}")
    if not a.no_case_json and not problems:
        for name, (arm_id, case_key, is_money) in expected.items():
            t = tasks / name
            cj = t / "environment/data/case.json"
            if not cj.is_file() or not (t / "task.toml").is_file() or not (t / "instruction.md").is_file() or not (t / "tests/test.sh").is_file():
                problems.append(f"{name}: missing required task file")
                break
            d = json.loads(cj.read_text())
            if d.get("arm_id") != arm_id or d.get("case_key") != case_key:
                problems.append(f"{name}: case.json arm/case mismatch")
                break
            if d.get("review_only") is not True or d.get("money_offer_approved_by_ram") is not False:
                problems.append(f"{name}: gate flags wrong (review_only={d.get('review_only')}, approved={d.get('money_offer_approved_by_ram')})")
                break
            if d.get("dummy_made_up") is not False:
                problems.append(f"{name}: dummy_made_up should be false")
                break
            if bool(d.get("money_offer")) != is_money:
                problems.append(f"{name}: money_offer mismatch")
                break
    if problems:
        print("NOT OK: " + "; ".join(problems))
        return 1
    manifest = "\n".join(sorted(actual)) + "\n"
    print(f"OK tasks={len(actual)} arms={len(arms)} cases={len(cases)} missing=0 extra=0 duplicates=0 "
          f"list_sha256={hashlib.sha256(manifest.encode()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
