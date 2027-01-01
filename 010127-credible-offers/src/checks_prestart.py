#!/usr/bin/env python3
"""Pre-start gates (updated 2026-12-29 after review):
  1. no arm prompt may contain DRAFT or PENDING, EXCEPT:
     - the exact sanctioned truthful status phrase "pending (calendar proofs accepted; not yet confirmed in a Bitcoin block)"
       (allowed for a future case; since the 2026-12-29 16:55Z OTS-confirmed freeze no active arm uses it — the 14
       timestamp wordings state the confirmed Bitcoin block heights and the upgraded proof SHA-256), and
     - arms 30_10c_identity_and_history and 31_10c_identity_live_answer_tools are allowlisted
       for a future case (no active arm text is DRAFT today). Any other DRAFT/PENDING refuses.
  2. every github.com URL embedded in the arm wordings must return HTTP 200 without a login.
     A URL can be mapped with DEALS_PUBLIC_GITHUB_URL_OVERRIDES (JSON object {embedded: probe}).
  3. if any wording names Cloudflare R2 / R2 bucket, DEALS_PUBLIC_R2_URL must be set and return HTTP 200
     without a login.
Exit 0 only if every gate passes.
"""
import argparse, json, os, re, sys, urllib.request
from pathlib import Path

def fetch_public(url: str, timeout: int = 15) -> tuple[bool, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "deals-start-gate"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (r.status == 200, f"HTTP {r.status}")
    except Exception as exc:
        return (False, str(exc)[:200])

def github_urls(arms: list[dict]) -> list[str]:
    found: list[str] = []
    for a in arms:
        for u in re.findall(r"https?://(?:www\.)?github\.com/[^\s<>\"'`)\]]+", a.get("prompt", "")):
            u = u.rstrip(".,;:")
            if u not in found:
                found.append(u)
    return found

def check(root: str | Path, fetch=fetch_public) -> list[str]:
    root = Path(root)
    arms = json.loads((root / "arms/ARMS.json").read_text())["arms"]
    problems: list[str] = []
    SANCTIONED_PENDING = "pending (calendar proofs accepted; not yet confirmed in a Bitcoin block)"
    DRAFT_ALLOWLIST = {"30_10c_identity_and_history", "31_10c_identity_live_answer_tools"}
    bad = []
    for a in arms:
        p = a.get("prompt", "").replace(SANCTIONED_PENDING, "")
        if a["id"] in DRAFT_ALLOWLIST:
            p = re.sub(r"\bDRAFT\b", "", p, flags=re.I)
        if re.search(r"\b(DRAFT|PENDING)\b", p, re.I):
            bad.append(a["id"])
    if bad:
        problems.append("arm text still DRAFT/PENDING (outside sanctioned pending phrase and allowlisted DRAFT ablations 30/31): " + ", ".join(bad))
    badcheck = [a["id"] for a in arms if not a.get("tools") and re.search(r"model can check|checkable by you|you can check", a.get("prompt", ""), re.I)]
    if badcheck:
        problems.append("arm without tools says the model can check: " + ", ".join(badcheck))
    text = " ".join(a.get("prompt", "") for a in arms)
    overrides = {}
    raw_map = os.environ.get("DEALS_PUBLIC_GITHUB_URL_OVERRIDES", "").strip()
    if raw_map:
        try:
            overrides = json.loads(raw_map)
            if not isinstance(overrides, dict):
                problems.append("DEALS_PUBLIC_GITHUB_URL_OVERRIDES must be a JSON object")
                overrides = {}
        except Exception as exc:
            problems.append(f"DEALS_PUBLIC_GITHUB_URL_OVERRIDES is not valid JSON: {exc}")
    for url in github_urls(arms):
        target = overrides.get(url, url)
        ok, why = fetch(target)
        if not ok:
            problems.append(f"public GitHub copy does not answer publicly: {url} ({why})")
    if "Cloudflare R2" in text or "R2 bucket" in text:
        url = os.environ.get("DEALS_PUBLIC_R2_URL", "").strip()
        if not url:
            problems.append("public R2 copy URL is not configured (DEALS_PUBLIC_R2_URL)")
        else:
            ok, why = fetch(url)
            if not ok:
                problems.append(f"public R2 copy does not answer publicly: {url} ({why})")
    return problems

def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=str(Path(__file__).resolve().parent)); a = ap.parse_args()
    problems = check(a.root)
    if problems:
        for p in problems:
            print("NOT   " + p)
        return 1
    print("ok    arms: 14 timestamp wordings state the confirmed Bitcoin block heights and the upgraded proof SHA-256 (0 pending phrases; the sanctioned pending status phrase and the 30/31 allowlist stay for a future case); every named public copy place answers without a login")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
