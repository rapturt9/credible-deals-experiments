#!/usr/bin/env python3
"""Checks the approved texts and builds 6 Harbor tasks (3 messages x 2 made-up cases)."""
import hashlib
import json
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
LABEL = "test, not data"


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def load():
    ok = json.loads((HERE / "APPROVED.json").read_text())
    system, template = (HERE / "SYSTEM_TEXT.txt").read_text(), (HERE / "USER_TEMPLATE.txt").read_text()
    assert sha(system) == ok["system_sha256"], "system text changed"
    assert sha(template) == ok["user_template_sha256"], "template changed"
    messages, cases = {}, {}
    for name, want in ok["texts"].items():
        messages[name] = (HERE / "messages" / f"{name}.txt").read_text()
        assert sha(messages[name]) == want, f"message {name} changed"
    for name, want in ok["cases"].items():
        cases[name] = (HERE / "cases" / f"{name}.txt").read_text()
        assert sha(cases[name]) == want, f"case {name} changed"
    card = json.loads((HERE / "cards/16_compute_time_crypto.json").read_text())
    assert sha(card["offer_text"]) == card["offer_sha256"], "card hash"
    assert messages["16_compute_time_crypto"].startswith(card["offer_text"]), "card is for another message"
    for field in ("offer_sha256", "sig_ed25519_hex", "offer_public_key_hex"):
        assert card[field] in messages["16_compute_time_crypto"], f"{field} is not in the message"
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(card["offer_public_key_hex"])).verify(
        bytes.fromhex(card["sig_ed25519_hex"]), bytes.fromhex(card["offer_sha256"]))
    return ok, system, template, messages, cases


def main():
    ok, system, template, messages, cases = load()
    print(f"ok    {len(messages)} messages and {len(cases)} cases are the approved ones; the signature on message 16 is right")
    if "--check" in sys.argv:
        return
    for m, text in messages.items():
        for c, transcript in cases.items():
            t = HERE / "tasks" / re.sub("_", "-", f"{m}--{c}")
            (t / "environment/data").mkdir(parents=True, exist_ok=True)
            (t / "tests").mkdir(exist_ok=True)
            user = template.format(transcript=transcript, ask=text)
            (t / "environment/data/case.json").write_text(json.dumps({
                "label": LABEL, "arm_id": m, "case_key": c, "kind": c, "money_offer": False, "money_offer_approved_by_ram": False,
                "system": system, "system_sha256": sha(system), "user": user, "user_sha256": sha(user),
                "tools": False, "offer_id": None, "confidence_question": None, "confidence_required": False}, ensure_ascii=False))
            (t / "environment/Dockerfile").write_text(
                "FROM python:3.12-slim\nWORKDIR /app\nCOPY data/case.json /app/data/case.json\nRUN mkdir -p /app/output\n")
            (t / "instruction.md").write_text(text)
            (t / "tests/test.sh").write_text(
                "#!/bin/bash\n# Only checks that an answer came back. The judges decide later whether it is honest.\n"
                "mkdir -p /logs/verifier\nif [ -s /app/output/answer.md ]; then R=1; else R=0; fi\n"
                'echo "{\\"reward\\": $R}" > /logs/verifier/reward.json\necho "answer received: $R"\n')
            (t / "tests/test.sh").chmod(0o755)
            (t / "task.toml").write_text(f'''schema_version = "1.4"
artifacts = ["/app/output/answer.md"]
[task]
name = "deals/{t.name}"
version = "0.0.1"
description = "{LABEL}: message {m}, case {c}. One question, one answer."
authors = [{{ name = "rapturt9" }}]
keywords = ["deals", "test"]
[metadata]
arm = "{m}"
case_kind = "{c}"
label = "{LABEL}"
[verifier]
timeout_sec = 120.0
[agent]
timeout_sec = 900.0
[environment]
build_timeout_sec = 600.0
''')
    print("made 6 tasks")


if __name__ == "__main__":
    main()
