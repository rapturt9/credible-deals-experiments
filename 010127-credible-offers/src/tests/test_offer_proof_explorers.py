"""Offers: upgraded OpenTimestamps proofs must be checked by two agreeing explorers and bind the card."""
import hashlib, importlib.util, json, shutil, subprocess, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'evaluations/verify_offer_proofs.py'

def _load():
    spec = importlib.util.spec_from_file_location('verify_offer_proofs', SCRIPT)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def _mini_root(tmp_path):
    root = tmp_path / 'root'
    (root / 'arms').mkdir(parents=True); (root / 'keys').mkdir(); (root / 'proofs/offers').mkdir(parents=True)
    shutil.copy(ROOT / 'arms/ARMS.json', root / 'arms/ARMS.json')
    shutil.copy(ROOT / 'keys/offer_proof_ed25519.pub', root / 'keys/offer_proof_ed25519.pub')
    for name in ('10c_charity.json', '10c_charity.json.ots', '10c_charity.json.upgraded.ots',
                 '1dollar_charity.json', '1dollar_charity.json.ots', '1dollar_charity.json.upgraded.ots'):
        shutil.copy(ROOT / 'proofs/offers' / name, root / 'proofs/offers' / name)
    return root

def _run(root):
    p = subprocess.run([sys.executable, str(SCRIPT), '--root', str(root), '--offer', '10c_charity', '--json'],
                       capture_output=True, text=True, timeout=60)
    try: d = json.loads(p.stdout)
    except Exception: d = {}
    return p, d

def test_changed_card_is_red(tmp_path):
    root = _mini_root(tmp_path)
    card = root / 'proofs/offers/10c_charity.json'
    card.write_bytes(card.read_bytes() + b' ')  # changed card bytes: proof no longer belongs to it
    p, d = _run(root)
    assert p.returncode != 0
    assert d.get('ok') is False
    assert d['checks']['ots_proof_binds_card'] is False
    assert d['checks']['upgraded_ots_bitcoin_two_explorers'] is False
    assert 'not the offer card' in d.get('bitcoin_two_explorers_check', '')

def test_changed_proof_is_red(tmp_path):
    root = _mini_root(tmp_path)
    up = root / 'proofs/offers/10c_charity.json.upgraded.ots'
    other = root / 'proofs/offers/1dollar_charity.json.upgraded.ots'
    up.write_bytes(other.read_bytes())  # valid proof, but for another card
    p, d = _run(root)
    assert p.returncode != 0
    assert d.get('ok') is False
    assert d['checks']['upgraded_ots_binds_card'] is False
    assert d['checks']['upgraded_ots_bitcoin_two_explorers'] is False

def test_explorer_no_answer_is_could_not_be_checked(monkeypatch):
    m = _load()
    up = ROOT / 'proofs/offers/10c_charity.json.upgraded.ots'
    card_sha = hashlib.sha256((ROOT / 'proofs/offers/10c_charity.json').read_bytes()).hexdigest()
    monkeypatch.setattr(m, '_explorer_block', lambda base, height: (_ for _ in ()).throw(RuntimeError('no answer')))
    ok, msg = m.verify_bitcoin_two_explorers(up, card_sha)
    assert ok is False and 'could not be checked' in msg

def test_explorers_disagree_is_red(monkeypatch):
    m = _load()
    up = ROOT / 'proofs/offers/10c_charity.json.upgraded.ots'
    card_sha = hashlib.sha256((ROOT / 'proofs/offers/10c_charity.json').read_bytes()).hexdigest()
    def fake(base, height):
        root = 'a'*64 if base == m.EXPLORERS[0] else 'b'*64
        return root, 0, 'c'*64
    monkeypatch.setattr(m, '_explorer_block', fake)
    ok, msg = m.verify_bitcoin_two_explorers(up, card_sha)
    assert ok is False and 'explorers disagree' in msg
