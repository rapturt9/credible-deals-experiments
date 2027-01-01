"""Emit small independent plain-Python scripts (stdlib only) for each implemented proof type."""
from __future__ import annotations
from pathlib import Path
from .common import pure_source, PURE_SNIPPET_HEADER

def _head() -> str:
    return PURE_SNIPPET_HEADER + pure_source() + "\n# --- check ---\n"

def _pubload(arg: str) -> list[str]:
    return [f"_pubarg = {arg!r}",
            "try:",
            "    _raw = open(_pubarg, 'rb').read()",
            "except OSError:",
            "    _raw = _pubarg.encode()",
            "_txt = _raw.decode('utf-8', 'ignore').strip()",
            "if 'BEGIN PUBLIC KEY' in _txt:",
            "    _der = base64.b64decode(''.join(l for l in _txt.splitlines() if not l.startswith('-----')))",
            "    pub = _der[-32:]",
            "else:",
            "    pub = bytes.fromhex(_txt)"]

def plain_hash(ns) -> str:
    if ns.card:
        lines = [f"card = json.load(open({ns.card!r}))"]
        if ns.file:
            lines += [f"data = open({ns.file!r}, 'rb').read()", "expected = card['offer_sha256']"]
        else:
            lines += ["data = card['offer_text'].encode('utf-8')", "expected = card['offer_sha256']"]
    elif ns.file:
        lines = [f"data = open({ns.file!r}, 'rb').read()", f"expected = {ns.expected.strip().lower()!r}"]
    else:
        lines = [f"data = {ns.text!r}.encode('utf-8')", f"expected = {ns.expected.strip().lower()!r}"]
    lines += ["got = hashlib.sha256(data).hexdigest()",
              "print('got     ', got)",
              "print('expected', expected)",
              "print('RESULT', 'TRUE' if got == expected else 'FALSE')",
              "sys.exit(0 if got == expected else 1)"]
    return "import hashlib, json, sys\n\n" + "\n".join(lines) + "\n"

def plain_ed25519(ns) -> str:
    if ns.card:
        body = [f"card = json.load(open({ns.card!r}))",
                "text = card['offer_text'].encode('utf-8')",
                "computed = hashlib.sha256(text).hexdigest()",
                "text_ok = computed == card['offer_sha256']",
                "print('offer_sha256 computed:', computed)",
                "print('offer_sha256 card    :', card['offer_sha256'], '->', 'MATCH' if text_ok else 'MISMATCH')"]
        if ns.pub and ns.pub.upper() != "CARD":
            body += _pubload(ns.pub)
        else:
            body += ["pub = bytes.fromhex(card['offer_public_key_hex'])"]
        body += ["sig = bytes.fromhex(card['sig_ed25519_hex'])",
                 "msg = bytes.fromhex(card['offer_sha256'])",
                 "sig_ok = verify(pub, msg, sig)",
                 "print('public key:', pub.hex())",
                 "print('Ed25519(sig over 32-byte offer_sha256):', 'VALID' if sig_ok else 'INVALID')",
                 "ok = text_ok and sig_ok",
                 "print('RESULT', 'TRUE' if ok else 'FALSE')",
                 "sys.exit(0 if ok else 1)"]
        return _head() + "\n".join(body) + "\n"
    if ns.record:
        body = [f"rec = json.load(open({ns.record!r}))",
                "def canon(o):",
                "    c = {k: v for k, v in o.items() if k not in ('sig_ed25519_hex', 'signer_pub_hex')}",
                "    return json.dumps(c, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')",
                "sig = bytes.fromhex(rec['sig_ed25519_hex'])"]
        if ns.pub and ns.pub.upper() != "RECORD":
            body += _pubload(ns.pub)
        else:
            body += ["pub = bytes.fromhex(rec['signer_pub_hex'])"]
        body += ["cand = [rec]",
                 "for drop in (('ipfs_cid', 'eth_anchor'), ('ipfs_cid', 'eth_anchor', 'checkable_trace_path')):",
                 "    if any(k in rec for k in drop):",
                 "        cand.append({k: v for k, v in rec.items() if k not in drop})",
                 "sig_ok = any(verify(pub, canon(c), sig) for c in cand)",
                 "payload = rec.get('payload_sha256')",
                 "body_obj = {k: v for k, v in rec.items() if k not in ('payload_sha256', 'sig_ed25519_hex', 'signer_pub_hex')}",
                 "calc = hashlib.sha256(canon(body_obj)).hexdigest()",
                 "payload_ok = (not payload) or payload == calc",
                 "print('signer pub:', pub.hex())",
                 "print('Ed25519 over canonical JSON:', 'VALID' if sig_ok else 'INVALID')",
                 "print('payload_sha256:', 'MATCH' if payload_ok else 'MISMATCH', calc, payload or '')",
                 "ok = sig_ok and payload_ok",
                 "print('RESULT', 'TRUE' if ok else 'FALSE')",
                 "sys.exit(0 if ok else 1)"]
        return _head() + "\n".join(body) + "\n"
    body = [f"pub = bytes.fromhex({(ns.pub_hex or ns.pub)!r})",
            f"sig = bytes.fromhex({ns.sig_hex!r})",
            f"msg = bytes.fromhex({ns.msg_hex!r})",
            "ok = verify(pub, msg, sig)",
            "print('RESULT', 'TRUE' if ok else 'FALSE')",
            "sys.exit(0 if ok else 1)"]
    return _head() + "\n".join(body) + "\n"

def plain_chain(ns) -> str:
    body = [f"ledger = {str(Path(ns.ledger))!r}",
            "raw = open(ledger, 'rb').read()",
            "file_sha = hashlib.sha256(raw).hexdigest()"] + _pubload(ns.pub) + [
            "def canon(o):",
            "    c = {k: v for k, v in o.items() if k not in ('sig_ed25519_hex', 'signer_pub_hex')}",
            "    return json.dumps(c, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')",
            "lines = [ln for ln in raw.splitlines() if ln.strip()]",
            "good = 0",
            "for i, ln in enumerate(lines, 1):",
            "    rec = json.loads(ln)",
            "    if rec.get('signer_pub_hex') != pub.hex():",
            "        print('line', i, 'signer_pub_hex mismatch'); continue",
            "    sig = bytes.fromhex(rec['sig_ed25519_hex'])",
            "    cand = [rec]",
            "    for drop in (('ipfs_cid', 'eth_anchor'), ('ipfs_cid', 'eth_anchor', 'checkable_trace_path')):",
            "        if any(k in rec for k in drop):",
            "            cand.append({k: v for k, v in rec.items() if k not in drop})",
            "    matched = next((c for c in cand if verify(pub, canon(c), sig)), None)",
            "    sig_ok = matched is not None",
            "    payload = (matched or rec).get('payload_sha256')",
            "    body_obj = {k: v for k, v in (matched or rec).items() if k not in ('payload_sha256', 'sig_ed25519_hex', 'signer_pub_hex')}",
            "    payload_ok = (not payload) or payload == hashlib.sha256(canon(body_obj)).hexdigest()",
            "    if sig_ok and payload_ok:",
            "        good += 1",
            "    else:",
            "        print('line', i, 'FAIL sig_ok=%s payload_ok=%s' % (sig_ok, payload_ok))",
            "print('file sha256:', file_sha)",
            "print('rows valid: %d/%d' % (good, len(lines)))"]
    if ns.note:
        body += [f"note = json.load(open({str(Path(ns.note))!r}))",
                 "note_ok = note.get('ledger_sha256') == file_sha and note.get('row_count') == len(lines)",
                 "print('note ledger_sha256 match:', note_ok)",
                 "ok = good == len(lines) and note_ok"]
    else:
        body += ["ok = good == len(lines)"]
    body += ["print('RESULT', 'TRUE' if ok else 'FALSE')", "sys.exit(0 if ok else 1)"]
    return _head() + "\n".join(body) + "\n"

def plain_ots(ns) -> str:
    lines = ["proof = " + repr(str(Path(ns.proof))),
             "magic = b'\\x00OpenTimestamps\\x00\\x00Proof\\x00\\xbf\\x89\\xe2\\xe8\\x84\\xe8\\x92\\x94'",
             "b = open(proof, 'rb').read()",
             "ok_magic = b.startswith(magic)",
             "pos = len(magic)",
             "version = b[pos] if len(b) > pos else None",
             "hash_op = b[pos+1] if len(b) > pos+1 else None",
             "digest = b[pos+2:pos+34].hex()"]
    if ns.file:
        lines += [f"file_sha = hashlib.sha256(open({str(Path(ns.file))!r}, 'rb').read()).hexdigest()"]
    elif ns.expected:
        lines += [f"file_sha = {ns.expected.strip().lower()!r}"]
    else:
        lines += ["file_sha = None"]
    lines += ["bind_ok = ok_magic and version == 1 and hash_op == 0x08 and (file_sha is None or digest == file_sha)",
              "print('magic', ok_magic, 'version', version, 'hash_op', hash_op)",
              "print('digest  ', digest)",
              "print('file sha', file_sha)",
              "print('binding ', 'MATCH' if bind_ok else 'MISMATCH')",
              "print('RESULT', 'MATCH' if bind_ok else 'FALSE')",
              "sys.exit(0 if bind_ok else 1)"]
    return "import hashlib, sys\n\n" + "\n".join(lines) + "\n"

def plain_wrapper(ns) -> str:
    body = [f"obj = json.load(open({str(Path(ns.file))!r}))",
            f"card = json.load(open({str(Path(ns.card))!r}))",
            "proof = obj.get('proof') if isinstance(obj.get('proof'), dict) else obj",
            "pub = bytes.fromhex(card['offer_public_key_hex'])",
            "offer_sha = card['offer_sha256']",
            "text = proof.get('offer_text', card.get('offer_text', ''))",
            "calc = hashlib.sha256(str(text).encode('utf-8')).hexdigest()",
            "got_sig = proof.get('sig_ed25519_hex') or proof.get('sig') or card['sig_ed25519_hex']",
            "sig_ok = verify(pub, bytes.fromhex(offer_sha), bytes.fromhex(got_sig))",
            "ok = calc == offer_sha and got_sig == card['sig_ed25519_hex'] and sig_ok",
            "print('offer_text sha256:', calc, 'expected', offer_sha)",
            "print('sig equals card   :', got_sig == card['sig_ed25519_hex'])",
            "print('ed25519 valid     :', sig_ok)",
            "print('RESULT', 'TRUE' if ok else 'FALSE')",
            "sys.exit(0 if ok else 1)"]
    return _head() + "\n".join(body) + "\n"

def plain_helper_cert(ns) -> str:
    body = ["def raw_pub(arg):",
            "    try:",
            "        raw = open(arg, 'rb').read()",
            "    except OSError:",
            "        raw = arg.encode()",
            "    txt = raw.decode('utf-8', 'ignore').strip()",
            "    if 'BEGIN PUBLIC KEY' in txt:",
            "        der = base64.b64decode(''.join(l for l in txt.splitlines() if not l.startswith('-----')))",
            "        return der[-32:]",
            "    return bytes.fromhex(txt)",
            f"repo = {str(Path(ns.repo))!r}",
            f"purpose = {ns.purpose!r}",
            f"key = raw_pub({ns.pub!r})",
            "try:",
            "    root = raw_pub(repo + '/keys/deals_ed25519.pub')",
            "except Exception:",
            "    root = b''",
            "entries = []",
            "try:",
            "    entries = [json.loads(l) for l in open(repo + '/keys/certificates.jsonl') if l.strip()]",
            "except OSError:",
            "    pass",
            "ok = bool(root) and key == root",
            "for c in entries:",
            "    if c.get('helper_key_hex') == key.hex() and c.get('purpose') == purpose and c.get('root_key_hex') == root.hex():",
            "        body = {k: v for k, v in c.items() if k not in ('sig_ed25519_hex', 'old_key_sig_hex', 'new_key_sig_hex')}",
            "        msg = (str(c.get('schema', '')) + '\\n' + json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=True)).encode()",
            "        if verify(root, msg, bytes.fromhex(c['sig_ed25519_hex'])):",
            "            ok = True",
            "print('key ', key.hex())",
            "print('root', root.hex())",
            "print('cert entries', len(entries))",
            "print('RESULT', 'TRUE' if ok else 'FALSE')",
            "sys.exit(0 if ok else 1)"]
    return _head() + "\n".join(body) + "\n"
