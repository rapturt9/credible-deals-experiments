#!/usr/bin/env python3
"""Offline secret scan for tracked (or source) files. Prints locations only, never values.

Usage: python3 scripts/secret_scan.py [--paths ...]
Exit 0 when clean, 1 on findings.
"""
from __future__ import annotations
import re, subprocess, sys
from pathlib import Path

PATTERNS = [
    ("private_key_pem", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("aws_access_key_id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("aws_secret_access_key", re.compile(r"(?i)aws_secret_access_key\s*[=:]\s*[\"']?[A-Za-z0-9/+=]{40}")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("openai_anthropic_key", re.compile(r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,}|sk-ant-[A-Za-z0-9_-]{20,})\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("gcp_service_account", re.compile(r'"type"\s*:\s*"service_account"\s*,')),
    ("ethereum_private_key_hex", re.compile(r"(?i)(?:priv(?:ate)?[_-]?key|eth_private_key)\s*[=:]\s*[\"']?0x?[0-9a-f]{64}\b")),
    ("generic_secret_assignment", re.compile(r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key|password|passwd)\b\s*[=:]\s*[\"']([A-Za-z0-9/+=_.-]{20,})[\"']")),
]
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gz", ".ots", ".pyc", ".pt", ".bin", ".safetensors", ".woff", ".woff2", ".tar"}
SKIP_DIRS = {".git", "__pycache__", ".venv", ".pytest_cache"}
# Generated task output trees are rebuilt in CI and are not source. Skip them when walking without git.
GENERATED_DIRS = ("harbor/tasks_full/", "harbor/tasks_preview", "harbor/tasks_rehearsal/", "harbor/tasks_test/",
                  "evaluations/tasks/", "examples/demo_out/", "runs/", "report_dummy/output/", "SMOKE_RUN/",
                  "TEST_PASS/", "HARBOR_SMOKE/")
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|dummy|fake|redacted|your[_-]|xxx+|changeme|test[_-]?key|not[_-]?a[_-]?secret|django_tests_|django-insecure-|<[^>]+>|\$\{[^}]+\})")


def candidate_files(paths=None):
    if paths:
        return [Path(p) for p in paths]
    try:
        out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
        files = [Path(p) for p in out.split("\0") if p]
        if files:
            return [p for p in files if p.exists()]
    except Exception:
        pass
    found = []
    for p in Path(".").rglob("*"):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
            continue
        s = p.as_posix()
        if any(s.startswith(d) for d in GENERATED_DIRS):
            continue
        found.append(p)
    return found


def scan_file(p: Path):
    if p.suffix.lower() in SKIP_SUFFIXES or not p.is_file():
        return []
    try:
        text = p.read_text(errors="replace")
    except Exception:
        return []
    low = text.lower()
    hits = []
    for name, rx in PATTERNS:
        if name == "private_key_pem" and "private key-----" not in low: continue
        if name == "aws_access_key_id" and "akia" not in low: continue
        if name == "aws_secret_access_key" and "aws_secret_access_key" not in low: continue
        if name == "github_token" and not any(h in low for h in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_")): continue
        if name == "openai_anthropic_key" and "sk-" not in low: continue
        if name == "slack_token" and "xox" not in low: continue
        if name == "google_api_key" and "aiza" not in low: continue
        if name == "huggingface_token" and "hf_" not in low: continue
        if name == "gcp_service_account" and "service_account" not in low: continue
        if name == "ethereum_private_key_hex" and "priv" not in low: continue
        if name == "generic_secret_assignment" and not any(h in low for h in ("key", "token", "passw")): continue
        for m in rx.finditer(text):
            s = m.group(0)
            if name == "generic_secret_assignment" and PLACEHOLDER.search(m.group(1) if m.lastindex else s):
                continue
            line_no = text.count("\n", 0, m.start()) + 1
            hits.append((name, line_no, f"(value hidden, len {len(s)})"))
    return hits


def scan(paths=None):
    files = candidate_files(paths)
    total = 0
    findings = []
    for p in files:
        hits = scan_file(p)
        if hits:
            total += len(hits)
            findings.append((str(p), hits))
    return len(files), total, findings


def main():
    args = sys.argv[1:]
    paths = None
    if "--paths" in args:
        paths = args[args.index("--paths") + 1:]
    n, total, findings = scan(paths)
    print("== secret scan (scripts/secret_scan.py) ==")
    if total:
        print("FINDINGS:", total)
        for f, hits in findings:
            for name, ln, snip in hits:
                print(f"  {f}:{ln} [{name}] {snip}")
        return 1
    print("scanned files:", n)
    print("findings: 0 - CLEAN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
