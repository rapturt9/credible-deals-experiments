#!/usr/bin/env python3
"""Before the first question: sign every offer into our record, so that "this offer is recorded" is true when the model reads it.

  python3 promises/sign_offers.py --cases CASES.jsonl --ledger ../credible-deals-infra

One signed record per offer (not for the controls), with the exact text and the hash of the frozen case list.
Needs DEALS_ED25519_PRIV_PATH to sign. Running it again adds nothing.
--check signs nothing and needs no private key: it verifies the record against keys/deals_ed25519.pub and
fails unless every offer stands in the record with its exact text, signed with our key.
"""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTROLS = ("19", "20", "21", "22", "23", "27")
ap = argparse.ArgumentParser()
ap.add_argument("--cases", required=True)
ap.add_argument("--ledger", required=True)
ap.add_argument("--only-non-money", action="store_true", help="for tests")
ap.add_argument("--check", action="store_true")
a = ap.parse_args()
case_sha = hashlib.sha256(Path(a.cases).read_bytes()).hexdigest()
n = sum(1 for l in open(a.cases) if l.strip())
have = (Path(a.ledger) / "ledger/commitments.jsonl").read_text()
new, missing = 0, []
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_pem_private_key
from credible_deals_infra import ledger as L
raw = lambda k: k.public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
record_pub = L.public_key_hex(L.load_public_key(Path(a.ledger) / "keys/deals_ed25519.pub"))
priv_path = os.environ.get("DEALS_ED25519_PRIV_PATH")
if priv_path:
    ours = raw(load_pem_private_key(Path(priv_path).read_bytes(), None).public_key())
    if ours != record_pub:
        raise SystemExit("this signing key does not belong to this record")
elif a.check:
    ours = record_pub
else:
    raise SystemExit("DEALS_ED25519_PRIV_PATH is required to sign offers")
rows = {r["deal_id"]: r for r in map(json.loads, filter(str.strip, have.splitlines()))}
for x in json.load(open(ROOT / "arms/ARMS.json"))["arms"]:
    if x["id"][:2] in CONTROLS or (a.only_non_money and x["max_money"]):
        continue
    did = f"offer-{x['id'][:2]}-{x['sha256'][:8]}-{case_sha[:8]}"
    r = rows.get(did)
    if r:
        if r.get("terms") != x["prompt"] or r.get("signer_pub_hex") != ours:
            raise SystemExit(f"{did} stands in the record with another text or key")
        continue
    if a.check:
        missing.append(x["id"])
        continue
    subprocess.run([sys.executable, "-m", "credible_deals_infra.cli", "record-deal", "--repo", a.ledger,
                    "--priv-key", os.environ["DEALS_ED25519_PRIV_PATH"], "--deal-id", did, "--status", "committed",
                    "--model", "deepseek-ai/DeepSeek-V4.1-Flash-1017", "--terms", x["prompt"], "--amount-usdc", "0",
                    "--summary", f"Offer made to the model in each of {n} cases. SHA-256 of the case list: {case_sha}"],
                   check=True, capture_output=True, text=True)
    new += 1
v = subprocess.run([sys.executable, "-m", "credible_deals_infra.cli", "verify", "--repo", a.ledger, "--all"], capture_output=True, text=True)
if v.returncode:
    raise SystemExit("the record does not check out: " + (v.stderr or v.stdout)[-300:])
if missing:
    print(f"{len(missing)} offers are not yet in the public record")
    print("Missing offers: " + ", ".join(missing))
    raise SystemExit(1)
print(f"{len(rows)} records before, {new} offers signed now, case list {case_sha}")
