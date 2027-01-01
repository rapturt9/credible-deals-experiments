"""Plan timestamp status: pending keeps Start off; confirmed needs two agreeing explorers."""
import hashlib, importlib.util, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def load():
    sp=importlib.util.spec_from_file_location('ots_verify', ROOT/'timestamps/ots_verify.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def test_pending_plan_proof_waits_for_bitcoin(tmp_path):
    from opentimestamps.core.op import OpSHA256
    from opentimestamps.core.timestamp import DetachedTimestampFile, Timestamp
    from opentimestamps.core.serialize import StreamSerializationContext
    from opentimestamps.core.notary import PendingAttestation
    data=b'made-up plan bytes'; dig=hashlib.sha256(data).hexdigest(); p=tmp_path/'plan.json'; p.write_bytes(data)
    ts=Timestamp(bytes.fromhex(dig)); ts.attestations.add(PendingAttestation('https://test.invalid'))
    ots=tmp_path/'plan.json.ots'
    with open(ots,'wb') as fh: DetachedTimestampFile(OpSHA256(),ts).serialize(StreamSerializationContext(fh))
    m=load(); status,msg=m.check_plan_confirmation(ots,dig)
    assert status=='pending' and msg=='made, waiting for Bitcoin (usually 1 to 2 hours)'
def test_wrong_plan_proof_fails(tmp_path):
    m=load(); ots=tmp_path/'x.ots'; ots.write_bytes(b'not an ots proof')
    status,msg=m.check_plan_confirmation(ots,'a'*64); assert status=='failed'
def test_confirmed_offer_proof_uses_two_explorers():
    m=load(); up=ROOT/'proofs/offers/10c_charity.json.upgraded.ots'; card=ROOT/'proofs/offers/10c_charity.json'
    status,msg=m.check_plan_confirmation(up, hashlib.sha256(card.read_bytes()).hexdigest())
    assert status=='confirmed' and 'both explorers agree' in msg
