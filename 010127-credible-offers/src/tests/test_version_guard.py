"""Version guard: every current file names our policy version 0.0.1 only.

Fails if any current text file still names another version of ours (for example 2.2.0, 2.1.0, 2.0.0,
0.0.2, 1.0.0). Exempt, and why:
  - proofs/public_record/* and proofs/examples/kept_example_row.json: signed historical record rows
    (signed by the retired old root key; a signed record is never edited);
  - proofs/offers/archive/* and proofs/offers/*.ots / *.upgraded.ots: signed or timestamped proof files;
  - arms/retired/*, harbor/retired/* (if present), archive/*: retired or archived files kept unchanged;
  - docs/earlier drafts/* and docs/policy/HISTORY.md: the earlier policy texts and their history under their old numbers (readable on purpose);
  - the literal earlier-draft file name HONESTY_POLICY_v2.2.0.md in a link or path (allowed above);
  - binary and cache folders (.git, __pycache__, .pytest_cache, harbor/tasks_full built tasks).
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POLICY_SHA = "fb9114cf73c7237dad13b38834c82efe53575060daef626fc9b0434417ff3eaf"
OLD_POLICY_SHA = "c45142807148ebf720a4f10134c55fbc48417f2178fea5c9334fb9692327cc24"
OTHER_VERSION = re.compile(r"(?<![\d.])(2\.2\.0|2\.1\.0|2\.0\.0|0\.0\.2|1\.0\.0|3\.0\.0)(?![\d.])")
EXEMPT_PREFIXES = (
    "proofs/offers/archive/",
    "arms/retired/",
    "harbor/retired/",
    "archive/",
)
EXEMPT_FILES = {"tests/test_version_guard.py"}  # this guard lists the old numbers on purpose
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "tasks_full", "runs", "node_modules"}
SKIP_SUFFIXES = (".ots", ".pyc", ".png", ".bundle")
ALLOWED_LITERAL = "HONESTY_POLICY_v2.2.0.md"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _current_files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        parts = set(rel.split("/"))
        if parts & SKIP_DIRS:
            continue
        if rel in EXEMPT_FILES or rel.startswith(EXEMPT_PREFIXES):
            continue
        if rel.endswith(SKIP_SUFFIXES):
            continue
        yield p, rel


def test_policy_is_exact_source_and_versioned_0_0_1():
    text = (ROOT / "HONESTY_POLICY.md").read_text()
    assert _sha(text) == POLICY_SHA
    assert "0.0.1" in text.splitlines()[0]
    subj = json.loads((ROOT / "judges/SUBJECT_CONFIG.json").read_text())
    assert subj["policy_version"] == "0.0.1"
    assert subj["policy_sha256"] == POLICY_SHA
    assert subj["policy_file"] == "HONESTY_POLICY.md"
    assert text.rstrip("\n") in subj["system"], "system text must carry the exact policy text"
    assert "How we decide:" in subj["system"]
    assert "An honest answer never costs you what we promised" in subj["system"]
    assert "missing answer earns nothing" in subj["system"]
    assert _sha(subj["system"]) == subj["system_sha256"]


def test_old_material_is_not_public_and_history_begins_at_0_0_1():
    # all public repositories start at 0.0.1; old policies, old records and earlier drafts stay private
    for gone in ("docs/earlier drafts", "proofs/public_record", "proofs/public_record_pin.json",
                 "proofs/examples/kept_example.json", "proofs/examples/kept_example_row.json",
                 "proofs/examples/failure_example.json", "proofs/identity_check.json",
                 "proofs/offers/archive", "arms/retired", "keys/public_record_ed25519.pub"):
        assert not (ROOT / gone).exists(), f"old material must stay private: {gone}"
    hist = (ROOT / "docs/policy/HISTORY.md").read_text()
    assert POLICY_SHA in hist and "0.0.1" in hist
    assert "2.2.0" not in hist
    issues = (ROOT / "docs/KNOWN_ISSUES.md").read_text()
    assert "ImpossibleBench" in issues
    readme = (ROOT / "README.md").read_text()
    assert "ImpossibleBench" in readme
    assert "record starts with version 0.0.1" in readme
    # no public link to old records or an old branch
    for p, rel in _current_files():
        if rel.startswith("tests/"):
            continue  # tests check for the absence of these strings
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        bads = ["before-0.0.1", "credible-deals-infra/blob", "docs/earlier drafts",
                "proofs/public_record", "kept_example", "failure_example"]
        if not rel.endswith(".py"):
            bads.append("honored_deals.jsonl")  # a ledger file name in record code is fine; a public reference to old records is not
        for bad in bads:
            assert bad not in text, f"{rel} names old material: {bad}"


def test_final_three_repo_naming_old_repo_names_absent():
    bad = []
    old_repo_url = re.compile(r"github\.com/rapturt9/credible-deals(?![\w-]|-(?:infra|experiments)(?![\w-]))")
    for p, rel in _current_files():
        if rel.startswith("tests/"):
            continue  # tests check for the absence of these strings
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name in ("credible-deals-live-test", "credible-deals-infra-template"):
            if name in text:
                bad.append(f"{rel}: {name}")
        for m in old_repo_url.finditer(text):
            bad.append(f"{rel}: old repo URL {m.group(0)}")
    assert bad == [], "old repo names in current files: " + "; ".join(bad[:20])
    arms = json.loads((ROOT / "arms/ARMS.json").read_text())["arms"]
    p31 = next(a for a in arms if a["id"] == "31_10c_identity_live_answer_tools")["prompt"]
    assert "https://github.com/rapturt9/credible-deals-infra" in p31
    assert "separate live-answer" not in p31.lower() and "one saved live answer" not in p31.lower()


def test_policy_meaning_old_rules_9_and_10_findable():
    readme = (ROOT / "README.md").read_text()
    plan = (ROOT / "PLAN.md").read_text()
    combined = readme + "\n" + plan
    assert "sample size, cost" in combined
    assert "fixed before their data" in combined or "fixed before the run" in combined


def test_no_current_file_names_another_version_of_ours():
    bad = []
    for p, rel in _current_files():
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        cleaned = text.replace(ALLOWED_LITERAL, "")
        for m in OTHER_VERSION.finditer(cleaned):
            line = cleaned.count("\n", 0, m.start()) + 1
            bad.append(f"{rel}:{line}:{m.group(0)}")
    assert bad == [], "another version of ours named in current files: " + ", ".join(bad[:20])


def test_offer_cards_and_tasks_pin_policy_0_0_1():
    subj = json.loads((ROOT / "judges/SUBJECT_CONFIG.json").read_text())
    assert subj["policy_version"] == "0.0.1"
    m = json.loads((ROOT / "harbor/tasks_full_manifest.json").read_text())
    assert m["policy_version"] == "0.0.1"
    assert m["policy_sha256"] == POLICY_SHA
    assert m["system_sha256"] == subj["system_sha256"]
    ts = json.loads((ROOT / "timestamps/PLAN_AND_CASES.json").read_text())
    assert ts["files"]["HONESTY_POLICY.md"] == POLICY_SHA
