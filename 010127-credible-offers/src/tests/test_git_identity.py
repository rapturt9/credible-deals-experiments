"""Every commit in the fresh public repository has the plain public identity only.

Author and committer must be `rapturt9 <13257684+rapturt9@users.noreply.github.com>`.
The test also passes when the folder has no .git (for example a source export).
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "rapturt9"
EMAIL = "13257684+rapturt9@users.noreply.github.com"


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def test_every_commit_author_and_committer_is_public_identity():
    if not (ROOT / ".git").exists():
        return
    r = _git("log", "--all", "--format=%an|%ae|%cn|%ce|%s")
    assert r.returncode == 0, r.stderr
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    assert lines, "expected at least one commit"
    bad = []
    for line in lines:
        an, ae, cn, ce, subject = line.split("|", 4)
        if an != NAME or ae != EMAIL or cn != NAME or ce != EMAIL:
            bad.append(line)
    assert bad == [], "commit with another identity: " + "; ".join(bad[:5])


def test_commit_messages_are_plain():
    if not (ROOT / ".git").exists():
        return
    r = _git("log", "--all", "--format=%s")
    assert r.returncode == 0, r.stderr
    for subject in r.stdout.splitlines():
        s = subject.lower()
        assert not re.search(r"\bu\d{3}\b", s), subject
        assert "merge branch" not in s and "merge pull request" not in s, subject
