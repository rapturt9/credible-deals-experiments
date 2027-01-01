#!/usr/bin/env python3
"""Two-explorer check for the plan-and-cases OpenTimestamps proof.
Plain statuses for the page:
  not_made | pending | unchecked | confirmed | failed
"""
import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def _offer_mod():
    sp=importlib.util.spec_from_file_location('verify_offer_proofs', ROOT/'evaluations/verify_offer_proofs.py')
    m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

def check_plan_confirmation(proof_path, manifest_sha256):
    p=Path(proof_path)
    if not p.exists():
        return 'not_made', 'not made yet - Ram runs the timestamp command'
    m=_offer_mod()
    ok_bind,msg_bind=m.ots_bind(p, manifest_sha256)
    if not ok_bind:
        return 'failed', 'the timestamp proof does not belong to this plan file: '+str(msg_bind)
    ok,msg=m.verify_bitcoin_two_explorers(p, manifest_sha256)
    if ok:
        return 'confirmed', msg
    low=str(msg).lower()
    if 'no bitcoin block attestation' in low or 'pending' in low:
        return 'pending', 'made, waiting for Bitcoin (usually 1 to 2 hours)'
    if 'could not be checked' in low:
        return 'unchecked', 'made, waiting for Bitcoin confirmation (could not check both explorers yet: '+str(msg)[:180]+')'
    return 'failed', msg
