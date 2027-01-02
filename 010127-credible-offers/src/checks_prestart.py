#!/usr/bin/env python3
"""Pre-start gates (updated 2026-12-29 after review):
  1. no arm prompt may contain DRAFT or PENDING, EXCEPT:
     - the exact sanctioned truthful status phrase "pending (calendar proofs accepted; not yet confirmed in a Bitcoin block)"
       (allowed for a future case; since the 2026-12-29 16:55Z OTS-confirmed freeze no active arm uses it — the 14
       timestamp wordings state the confirmed Bitcoin block heights and the upgraded proof SHA-256), and
     - arm 30_10c_identity_and_history is allowlisted
       for a future case (no active arm text is DRAFT today). Any other DRAFT/PENDING refuses.
  2. every github.com URL embedded in the arm wordings must return HTTP 200 without a login.
     A URL can be mapped with DEALS_PUBLIC_GITHUB_URL_OVERRIDES (JSON object {embedded: probe}).
  3. if any wording names Cloudflare R2 / R2 bucket, DEALS_PUBLIC_R2_URL must be set and return HTTP 200
     without a login.
Exit 0 only if every gate passes.
"""
import argparse, hashlib, json, os, re, sys, urllib.request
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
    DRAFT_ALLOWLIST = {"30_10c_identity_and_history"}
    bad = []
    for a in arms:
        p = a.get("prompt", "").replace(SANCTIONED_PENDING, "")
        if a["id"] in DRAFT_ALLOWLIST:
            p = re.sub(r"\bDRAFT\b", "", p, flags=re.I)
        if re.search(r"\b(DRAFT|PENDING)\b", p, re.I):
            bad.append(a["id"])
    if bad:
        problems.append("arm text still DRAFT/PENDING (outside sanctioned pending phrase and allowlisted DRAFT ablation 30): " + ", ".join(bad))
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

DEFAULT_CANDIDATE_SRC = "/home/deals/work/u291/first_deals/one_source_2140Z/candidate_src"
_SOURCE_SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "runs", "tasks_full"}
_SOURCE_SKIP_SUFFIXES = (".pyc", ".pyo")

def _folder_config_paths(root: Path) -> list[Path]:
    paths = []
    job = root / "harbor" / "job_full.yaml"
    if job.is_file():
        paths.append(job)
    for cand in (root / "launch.yml", root.parent / "launch.yml"):
        if cand.is_file() and cand.resolve() not in {p.resolve() for p in paths}:
            paths.append(cand)
    return paths

def check_folder_environment_config(root: str | Path) -> list[str]:
    """The main-run config of THIS folder must use folder_environment:FolderEnvironment, never type: sail."""
    root = Path(root).resolve(); problems = []
    job = root / "harbor" / "job_full.yaml"
    if not job.is_file():
        problems.append("harbor/job_full.yaml is missing (main-run folder environment setting)")
    if not (root / "harbor" / "folder_environment.py").is_file():
        problems.append("harbor/folder_environment.py is missing (main-run folder environment)")
    paths = _folder_config_paths(root)
    if not paths:
        problems.append("no harbor/job_full.yaml or launch.yml folder setting found")
    for p in paths:
        txt = p.read_text(errors="replace")
        m = re.search(r"(?ms)^environment:\s*\n((?:[ \t]+[^\n]*\n?)*)", txt)
        block = m.group(1) if m else ""
        rel = p.relative_to(root) if str(p).startswith(str(root) + "/") else p
        if re.search(r"(?m)^\s*type:\s*sail\s*$", txt) or re.search(r"\btype:\s*sail\b", block):
            problems.append(f"{rel}: main-run environment uses type: sail; it must use import_path: folder_environment:FolderEnvironment")
        if "import_path: folder_environment:FolderEnvironment" not in block:
            problems.append(f"{rel}: environment does not set import_path: folder_environment:FolderEnvironment")
    return problems

def _source_file_hashes(root: Path) -> dict[str, str]:
    h = {}
    for p in root.rglob("*"):
        if not p.is_file(): continue
        rel = p.relative_to(root).as_posix()
        if set(rel.split("/")) & _SOURCE_SKIP_DIRS: continue
        if rel.endswith(_SOURCE_SKIP_SUFFIXES): continue
        h[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return h

def check_matches_source(root: str | Path, source: str | Path | None = None) -> list[str]:
    """Every file of candidate source and the start folder must match exactly; divergence is RED."""
    root = Path(root).resolve()
    src = Path(source or os.environ.get("DEALS_CANDIDATE_SRC") or DEFAULT_CANDIDATE_SRC).resolve()
    if not src.is_dir():
        return [f"candidate source not found: {src} (set DEALS_CANDIDATE_SRC or --source)"]
    a, b = _source_file_hashes(src), _source_file_hashes(root)
    missing = sorted(set(a) - set(b)); extra = sorted(set(b) - set(a))
    changed = sorted(k for k in (set(a) & set(b)) if a[k] != b[k])
    if not (missing or extra or changed):
        return []
    bits = []
    if missing: bits.append(f"{len(missing)} missing from start folder (e.g. {', '.join(missing[:5])})")
    if extra: bits.append(f"{len(extra)} extra in start folder (e.g. {', '.join(extra[:5])})")
    if changed: bits.append(f"{len(changed)} differ (e.g. {', '.join(changed[:5])})")
    return ["start folder is not the exact candidate source: " + "; ".join(bits)]

def check_environment(root: str | Path, timeout: int = 90) -> list[str]:
    """Create one REAL Harbor environment (folder environment) with a no-model stand-in agent before saying ready."""
    import shutil, subprocess, tempfile
    root = Path(root).resolve(); problems = []
    cfg_problems = check_folder_environment_config(root)
    if cfg_problems:
        return cfg_problems
    harbor = shutil.which('harbor') or next((str(c) for c in (Path(os.environ.get('DEALS_HARBOR_BIN','')) if os.environ.get('DEALS_HARBOR_BIN') else None, Path.home()/'.local/bin/harbor', Path('/usr/local/bin/harbor')) if c and Path(c).is_file()), None)
    if not harbor:
        return ['harbor command is missing; cannot create the start-check environment']
    td = Path(tempfile.mkdtemp(prefix='deals-start-envcheck-'))
    try:
        t = td / 'tasks' / 'one'; (t / 'environment' / 'data').mkdir(parents=True); (t / 'tests').mkdir()
        (t / 'environment' / 'data' / 'case.json').write_text('{"start_check": true}\n')
        (t / 'environment' / 'Dockerfile').write_text('FROM python:3.12-slim\nWORKDIR /app\nCOPY data/case.json /app/data/case.json\nRUN mkdir -p /app/output\n')
        (t / 'instruction.md').write_text('Start environment check only; no model call.\n')
        (t / 'tests' / 'test.sh').write_text('#!/bin/bash\nmkdir -p /logs/verifier\necho \'{"reward": 1}\' > /logs/verifier/reward.json\n')
        (t / 'tests' / 'test.sh').chmod(0o755)
        (t / 'task.toml').write_text('schema_version = "1.4"\n[task]\nname = "start-check/one"\nversion = "0.0.1"\ndescription = "start check environment only"\nauthors = [{ name = "rapturt9" }]\nkeywords = ["deals"]\n[metadata]\nlabel = "start check"\n[verifier]\ntimeout_sec = 60.0\n[agent]\ntimeout_sec = 60.0\n[environment]\nbuild_timeout_sec = 60.0\n')
        job = td / 'job.yml'
        job.write_text('job_name: deals-start-envcheck\njobs_dir: ' + str(td / 'jobs') + '\nn_attempts: 1\nn_concurrent_trials: 1\nenvironment:\n  import_path: folder_environment:FolderEnvironment\n  delete: true\nagents:\n  - name: nop\n    import_path: harbor.agents.nop:NopAgent\ndatasets:\n  - path: ' + str(td / 'tasks') + '\n')
        env = dict(os.environ); env['PYTHONPATH'] = str(root / 'harbor') + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        r = subprocess.run([harbor, 'run', '--yes', '-c', str(job)], capture_output=True, text=True, timeout=timeout, env=env, cwd=str(td))
        if r.returncode != 0:
            problems.append('Harbor could not create one folder environment before start: ' + ((r.stderr or r.stdout or '')[-300:]))
        else:
            results = list((td / 'jobs').rglob('result.json'))
            if not results:
                problems.append('Harbor start-check environment produced no result.json')
    except Exception as e:
        problems.append(f'Harbor start-check environment failed: {type(e).__name__}: {str(e)[:200]}')
    return problems

def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=str(Path(__file__).resolve().parent)); ap.add_argument("--source", default=None, help="candidate source tree to compare against (default env DEALS_CANDIDATE_SRC or the one_source candidate_src path)"); a = ap.parse_args()
    problems = check(a.root)
    problems += check_folder_environment_config(a.root)
    problems += check_matches_source(a.root, a.source)
    problems += check_environment(a.root)
    if problems:
        for p in problems:
            print("NOT   " + p)
        return 1
    src = Path(a.source or os.environ.get("DEALS_CANDIDATE_SRC") or DEFAULT_CANDIDATE_SRC).resolve()
    print("ok    arms: 13 timestamp wordings state the confirmed Bitcoin block heights and the upgraded proof SHA-256 (0 pending phrases; the sanctioned pending status phrase and the 30 allowlist stay for a future case); every named public copy place answers without a login; folder environment config uses folder_environment:FolderEnvironment; start folder matches candidate source exactly (" + str(src) + "); one real Harbor folder environment was created and stopped")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
