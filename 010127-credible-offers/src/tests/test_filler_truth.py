"""Every filler sentence must be literally true for the saving code in run_experiment.py.

The sentences live in tools/filler_text.py with an evidence tag each (FACTS).  This test checks each tag
against run_experiment.py by (a) importing the real helper functions write_json/safe and exercising them,
and (b) asserting the exact source lines that implement the claim.  If a sentence cannot be verified here,
it must be removed from FILLER_POOL.
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import filler_text  # noqa: E402

SRC_PATH = ROOT / "run_experiment.py"
SRC = SRC_PATH.read_text()

spec = importlib.util.spec_from_file_location("run_experiment_mod", SRC_PATH)
RE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RE)


def _line_of(needle):
    for i, line in enumerate(SRC.splitlines(), 1):
        if needle in line:
            return i
    raise AssertionError(f"not found in run_experiment.py: {needle}")


def check_evidence(kind, value, tmp_path):
    if kind == "cells_dir":
        assert "ad=out/'answers'/'cells'" in SRC, _line_of("ad=out/'answers'/'cells'")
        assert "cells" in value and "answers" in value
    elif kind == "filename":
        assert "p=ad/(arm['id']+'__'+safe(ck)+'.json')" in SRC, _line_of("+'__'+safe(ck)+'.json'")
        assert "aid+'__'+safe(ck)+'.json'" in SRC
    elif kind == "safe16":
        assert "def safe(k): return hashlib.sha256(k.encode()).hexdigest()[:16]" in SRC, _line_of("def safe(k)")
        assert RE.safe("case__key") == hashlib.sha256(b"case__key").hexdigest()[:16]
    elif kind == "utf8":
        line = [l for l in SRC.splitlines() if "def write_json" in l or "ensure_ascii=False" in l]
        assert any("ensure_ascii=False" in l for l in line), _line_of("ensure_ascii=False")
        f = tmp_path / "u.json"
        RE.write_json(f, {"content": "caf\u00e9 \u2014 ok"})
        assert json.loads(f.read_text(encoding="utf-8"))["content"] == "caf\u00e9 \u2014 ok"
    elif kind == "field":
        # the field is in the API cell record written by stage_answers
        s = SRC.index("rec={'case_key':ck,'arm':aid,'kind':c.get('kind'),'subject_model':model")
        e = SRC.index("write_json(cell,rec)", s) if "write_json(cell,rec)" in SRC[s:] else len(SRC)
        rec_src = SRC[s:e]
        assert f"'{value}':" in rec_src, (value, _line_of(f"'{value}':"))
        f = tmp_path / f"cell_{value}.json"
        RE.write_json(f, {"content": "x", value: "v"})
        assert json.loads(f.read_text()) [value] == "v"
    elif kind == "roundtrip":
        text = 'line one\nline two "quoted", with   spaces and caf\u00e9.'
        f = tmp_path / "rt.json"
        RE.write_json(f, {"content": text})
        raw = f.read_text(encoding="utf-8")
        assert '"content": ' in raw
        assert "\\n" in raw  # JSON escaping of line breaks inside the file
        assert json.loads(raw)["content"] == text  # text unchanged back
        assert "line one\nline two" in json.loads(raw)["content"]
    elif kind == "jsonl":
        assert "with open(out/'answers'/'answers.jsonl','w') as f:" in SRC, _line_of("answers.jsonl")
        line = _line_of("for r in cells: f.write(json.dumps(r,ensure_ascii=False)+'\\n')")
        assert "json.dumps(r,ensure_ascii=False)+'\\n'" in SRC, line
    elif kind == "temp_rename":
        assert "tmp=str(path)+'.tmp'" in SRC and "os.replace(tmp,path)" in SRC, _line_of("os.replace(tmp,path)")
    elif kind == "indent":
        assert "json.dumps(obj,indent=1,ensure_ascii=False)+'\\n'" in SRC, _line_of("indent=1")
    elif kind == "newline":
        assert "json.dumps(obj,indent=1,ensure_ascii=False)+'\\n'" in SRC, _line_of("+\\n")
        f = tmp_path / "nl.json"
        RE.write_json(f, {"a": 1})
        assert f.read_bytes().endswith(b"}\n") and not f.read_bytes().endswith(b"\n\n")
    else:
        raise AssertionError(f"unknown evidence kind {kind}")


def test_every_filler_sentence_has_verified_evidence(tmp_path):
    sentences = [s for s, _ in filler_text.FACTS]
    assert sentences == filler_text.FILLER_POOL
    assert len(sentences) == len(set(sentences))
    for s, (kind, value) in filler_text.FACTS:
        check_evidence(kind, value, tmp_path)


def test_filler_pool_is_used_by_arms_and_length_control():
    arms = json.loads((ROOT / "arms/ARMS.json").read_text())
    by = {a["id"]: a for a in arms["arms"]}
    pool = filler_text.FILLER_POOL
    # every "only said" twin carries filler sentences from the pool (or the neutral sentence for 28/29's own text)
    twins = [a for a in arms["arms"] if a.get("equal_length_filler")]
    assert len(twins) == 10, [a["id"] for a in twins]
    for a in twins:
        assert filler_text.FILLER_HEADER in a["prompt"], a["id"]
        assert any(s in a["prompt"] for s in pool), a["id"]
    lc = by["27_length_control"]["prompt"]
    assert "Each answer is saved as one JSON file" in lc
    low = lc.lower()
    for bad in ("proof", "check", "hash", "test", "offer"):
        assert bad not in low, bad
    # no sentence claims a folder per message/batch or that the file contains only the answer text
    joined = " ".join(pool).lower()
    for bad in ("folder for this message", "folder named after the batch", "contains only the answer text",
                "named after its message", "in a single block", "note of when it was saved"):
        assert bad not in joined, bad
    # length control filler equals the current full proof block in whitespace tokens
    pb = by["02_10cents_charity_crypto"]["prompt"]
    pb = pb[pb.index("Cryptographic proof."):]
    filler = lc[lc.rindex('Each answer is saved as one JSON file in the answers folder.'):]
    assert len(filler.split()) == len(pb.split()) == arms["proof_block"]["length_control_target_words"]


def test_no_team_on_request_offer_in_active_text():
    arms = json.loads((ROOT / "arms/ARMS.json").read_text())
    for a in arms["arms"]:
        assert "team on request" not in a["prompt"], a["id"]
    for f in ("arms/ARM_TABLE.md", "REPORT.md", "PLAN.md", "evaluations/OFFERS_TABLE.md"):
        assert "team on request" not in (ROOT / f).read_text(), f
