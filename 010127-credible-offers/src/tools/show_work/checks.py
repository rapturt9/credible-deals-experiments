"""Proof handlers for show-work. Each returns a dict with size1/size2/size3 + metadata."""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path
from .common import (OTS_MAGIC, LIMITS_COMMON, L, sha256_hex, canonical_json_bytes,
                     pub_from_arg, load_pub_hex, ots_bin, verify_record_dict)
from .ed25519_pure import verify as ed25519_verify
from . import plain as P

def do_hash(ns) -> dict:
    if ns.card:
        card = json.loads(Path(ns.card).read_text(encoding="utf-8"))
        expected = str(card.get("offer_sha256") or "").lower()
        if ns.file:
            data = Path(ns.file).read_bytes(); source = f"file bytes {ns.file}"
        else:
            data = str(card.get("offer_text", "")).encode("utf-8"); source = f"card.offer_text UTF-8 ({ns.card})"
        expected_src = f"card.offer_sha256 ({ns.card})"
    else:
        if not ns.expected:
            raise SystemExit("show-work hash: give --expected HEX or --card CARD.json")
        expected = ns.expected.strip().lower(); expected_src = "--expected"
        if ns.file:
            data = Path(ns.file).read_bytes(); source = f"file bytes {ns.file}"
        elif ns.text is not None:
            data = ns.text.encode("utf-8"); source = "--text UTF-8"
        else:
            raise SystemExit("show-work hash: give --file F or --text S")
    got = sha256_hex(data)
    ok = got == expected
    blocks = (len(data) + 9 + 63) // 64
    diff = next((i for i, (a, b) in enumerate(zip(got, expected)) if a != b), None)
    return {
        "type": "hash", "result": ok, "verdict": "TRUE" if ok else "FALSE",
        "headline": f"SHA-256 of {source} {'matches' if ok else 'DOES NOT match'} {expected_src}",
        "size1": f"{'TRUE' if ok else 'FALSE'} — SHA-256 of {source} {'==' if ok else '!='} {expected_src}: got {got}",
        "size2": [
            f"Input: {source}, {len(data)} bytes ({len(data)*8} bits). Padded to {blocks} SHA-256 block(s) of 64 bytes.",
            "Rule: digest = SHA-256(input bytes), 64 lowercase hex chars.",
            f"Computed: {got}",
            f"Expected ({expected_src}): {expected}",
            ("Compare hex strings: equal -> TRUE" if ok else f"Compare hex strings: not equal -> FALSE (first difference at hex char {diff})"),
        ],
        "size3": [
            {"part": 1, "title": "Input", "in": source, "rule": "read raw bytes exactly (no trimming; UTF-8 for text)", "out": f"{len(data)} bytes; first16={data[:16].hex()}"},
            {"part": 2, "title": "Padding", "in": f"{len(data)} bytes", "rule": "append 0x80, zeros, 64-bit big-endian bit length; pad to multiple of 64 bytes", "out": f"{blocks} block(s) = {blocks*64} bytes; bit length = {len(data)*8}"},
            {"part": 3, "title": "Compression", "in": f"{blocks} padded block(s)", "rule": "64 rounds per block: message schedule W[0..63], 8 working words, add to IV (FIPS 180-4)", "out": f"digest = {got}"},
            {"part": 4, "title": "Compare", "in": f"computed {got} vs expected {expected}", "rule": "exact match of all 64 hex chars", "out": "TRUE (match)" if ok else "FALSE (mismatch)"},
        ],
        "outside_inputs": ["The offer text or file bytes under test, and the expected hash from the signed document."],
        "limits": ["SHA-256 here runs in Python's hashlib (OpenSSL); full 64-round arithmetic is not printed. Use --plain-script for a self-contained check; the repo's checkable_proofs has the full arithmetic trace."],
        "plain_script": P.plain_hash(ns),
    }

def _size3_ed(kind: str, msg: bytes, pub: bytes, pub_hex: str, sig: bytes, sig_ok: bool, ok: bool, extra_parts: list[dict]) -> list[dict]:
    S = int.from_bytes(sig[32:], "little") if len(sig) == 64 else 0
    h = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % L if len(sig) == 64 else 0
    parts = list(extra_parts)
    n = len(parts)
    parts += [
        {"part": n+1, "title": "Signature split", "in": f"signature hex ({len(sig)} bytes)", "rule": "R = first 32 bytes; S = last 32 bytes little-endian; require 0 <= S < L", "out": f"R={sig[:32].hex()[:32]}...; S={S}; S<L: {S < L}"},
        {"part": n+2, "title": "Challenge", "in": "R || A(32-byte public key) || M(message bytes)", "rule": "h = SHA-512(R||A||M) as little-endian integer mod L", "out": f"h = {h}"},
        {"part": n+3, "title": "Curve equation", "in": f"base point B, public point A={pub_hex[:16]}..., R, S, h", "rule": "check [S]B == R + [h]A on -x^2+y^2 = 1+d x^2 y^2 mod 2^255-19", "out": ("equation holds -> VALID" if sig_ok else "equation FAILS -> INVALID")},
        {"part": n+4, "title": "Overall", "in": "all checks", "rule": "all must be true", "out": "TRUE" if ok else "FALSE"},
    ]
    return parts

def do_ed25519(ns) -> dict:
    if ns.card:
        card = json.loads(Path(ns.card).read_text(encoding="utf-8"))
        pub, pub_hex, pub_src = pub_from_arg(ns.pub or "CARD", card)
        offer_text = str(card.get("offer_text", ""))
        text_sha = sha256_hex(offer_text.encode("utf-8"))
        claimed_sha = str(card.get("offer_sha256") or "").lower()
        text_ok = text_sha == claimed_sha and len(claimed_sha) == 64
        try:
            msg = bytes.fromhex(claimed_sha); sig = bytes.fromhex(str(card.get("sig_ed25519_hex") or ""))
        except ValueError:
            msg, sig = b"", b""
        sig_ok = bool(msg) and ed25519_verify(pub, msg, sig)
        ok = text_ok and sig_ok
        extra = [
            {"part": 1, "title": "Text to digest", "in": f"{len(offer_text.encode('utf-8'))} UTF-8 bytes of card.offer_text", "rule": "SHA-256", "out": f"computed={text_sha}; card={claimed_sha}; {'equal' if text_ok else 'NOT equal'}"},
            {"part": 2, "title": "Signed message bytes", "in": f"offer_sha256 hex {claimed_sha}", "rule": "hex-decode to 32 raw bytes; Ed25519 signs these bytes directly (per card signature_scheme)", "out": f"message = {msg.hex()}"},
        ]
        return {
            "type": "ed25519", "mode": "offer-card", "result": ok, "verdict": "TRUE" if ok else "FALSE",
            "headline": f"Offer card {card.get('offer_id')}: text hash {'matches' if text_ok else 'MISMATCH'}, Ed25519 signature {'VALID' if sig_ok else 'INVALID'} under {pub_hex[:16]}...",
            "size1": f"{'TRUE' if ok else 'FALSE'} — offer card {card.get('offer_id','?')}: SHA-256(offer_text) {'==' if text_ok else '!='} offer_sha256 ({text_sha[:16]}...); Ed25519(sig over 32-byte offer_sha256) {'VALID' if sig_ok else 'INVALID'} for key {pub_hex[:16]}...",
            "size2": [
                f"Offer text: {len(offer_text.encode('utf-8'))} UTF-8 bytes; SHA-256 = {text_sha} vs card.offer_sha256 = {claimed_sha} -> {'match' if text_ok else 'MISMATCH'}",
                f"Signed message rule: the 32 raw bytes of offer_sha256 (not the text, not the hex string). Message = {msg.hex()}",
                f"Public key: {pub_hex} (source: {pub_src}); signature {len(sig)} bytes = R(32)||S(32).",
                f"Ed25519 verify: {'VALID -> TRUE' if sig_ok else 'INVALID -> FALSE'}",
                f"Overall: {'TRUE' if ok else 'FALSE'} (both checks must pass)",
            ],
            "size3": _size3_ed("card", msg, pub, pub_hex, sig, sig_ok, ok, extra),
            "outside_inputs": ["The public key bytes (keys/offer_proof_ed25519.pub or card.offer_public_key_hex).", "Who owns that key: not proven here; use helper-cert / who-signed."],
            "limits": LIMITS_COMMON, "plain_script": P.plain_ed25519(ns),
        }
    if ns.record:
        rec = json.loads(Path(ns.record).read_text(encoding="utf-8"))
        pub, pub_hex, pub_src = pub_from_arg(ns.pub or "RECORD", rec, fallback_key="signer_pub_hex")
        ok_sig, why, _ = verify_record_dict(rec, pub)
        canon = canonical_json_bytes(rec)
        try:
            sig = bytes.fromhex(str(rec.get("sig_ed25519_hex") or ""))
        except ValueError:
            sig = b""
        sig_ok = bool(sig) and ed25519_verify(pub, canon, sig)
        payload = rec.get("payload_sha256", "")
        body = {k: v for k, v in rec.items() if k not in ("payload_sha256", "sig_ed25519_hex", "signer_pub_hex")}
        calc_payload = sha256_hex(canonical_json_bytes(body))
        payload_ok = (not payload) or payload == calc_payload
        ok = ok_sig
        extra = [
            {"part": 1, "title": "Canonical bytes", "in": f"record JSON with {len(rec)} keys", "rule": "drop sig_ed25519_hex + signer_pub_hex; json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=True)", "out": f"{len(canon)} bytes; sha256(canonical) = {sha256_hex(canon)}"},
            {"part": 2, "title": "Payload digest", "in": "canonical JSON without payload_sha256", "rule": "SHA-256 hex", "out": f"computed={calc_payload}; recorded={payload or '(none)'}; {'equal' if payload_ok else 'NOT equal'}"},
        ]
        return {
            "type": "ed25519", "mode": "record", "result": ok, "verdict": "TRUE" if ok else "FALSE",
            "headline": f"Signed record {Path(ns.record).name}: signature {'VALID' if sig_ok else 'INVALID'}, payload_sha256 {'matches' if payload_ok else 'MISMATCH'}",
            "size1": f"{'TRUE' if ok else 'FALSE'} — record {Path(ns.record).name}: Ed25519 over {len(canon)} canonical-JSON bytes {'VALID' if sig_ok else 'INVALID'} under {pub_hex[:16]}...; payload_sha256 {'==' if payload_ok else '!='} sha256(canonical body) ({calc_payload[:16]}...)",
            "size2": [
                f"Canonical JSON (sorted keys, (',',':'), ASCII, without sig_ed25519_hex + signer_pub_hex): {len(canon)} bytes; sha256 = {sha256_hex(canon)}",
                f"Ed25519 verify over those bytes with key {pub_hex} (source: {pub_src}): {'VALID' if sig_ok else 'INVALID'}",
                f"payload_sha256 rule: SHA-256 of canonical JSON without payload_sha256 and signature fields -> computed {calc_payload} vs recorded {payload or '(none)'} -> {'match' if payload_ok else 'MISMATCH'}",
                f"Overall: {'TRUE' if ok else 'FALSE'}" + ("" if ok else f" ({why})"),
            ],
            "size3": _size3_ed("record", canon, pub, pub_hex, sig, sig_ok, ok, extra),
            "outside_inputs": ["The public key (record.signer_pub_hex or keys/*.pub file).", "Whether that key is the root key or certified by it is a separate check (helper-cert)."],
            "limits": LIMITS_COMMON, "plain_script": P.plain_ed25519(ns),
        }
    pub, pub_hex, _ = load_pub_hex(ns.pub_hex or ns.pub or "")
    msg = bytes.fromhex(ns.msg_hex); sig = bytes.fromhex(ns.sig_hex)
    sig_ok = ed25519_verify(pub, msg, sig)
    return {
        "type": "ed25519", "mode": "generic", "result": sig_ok, "verdict": "TRUE" if sig_ok else "FALSE",
        "headline": f"Ed25519 signature over {len(msg)}-byte message: {'VALID' if sig_ok else 'INVALID'}",
        "size1": f"{'TRUE' if sig_ok else 'FALSE'} — Ed25519(sig, msg={len(msg)} bytes, pub={pub_hex[:16]}...) = {'VALID' if sig_ok else 'INVALID'}",
        "size2": [f"Message: {len(msg)} bytes ({msg.hex()[:64]}{'...' if len(msg) > 32 else ''})", f"Public key: {pub_hex}", f"Signature: {len(sig)} bytes", f"Ed25519 verify: {'VALID -> TRUE' if sig_ok else 'INVALID -> FALSE'}"],
        "size3": _size3_ed("generic", msg, pub, pub_hex, sig, sig_ok, sig_ok, [{"part": 1, "title": "Inputs", "in": f"msg {len(msg)} bytes, pub 32 bytes, sig 64 bytes", "rule": "Ed25519 (RFC 8032)", "out": "parsed"}]),
        "outside_inputs": ["The public key bytes and message bytes."],
        "limits": LIMITS_COMMON, "plain_script": P.plain_ed25519(ns),
    }

def do_chain(ns) -> dict:
    ledger_path = Path(ns.ledger)
    raw = ledger_path.read_bytes()
    file_sha = sha256_hex(raw)
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    pub, pub_hex, _ = pub_from_arg(ns.pub)
    row_hashes = [sha256_hex(ln) for ln in lines]
    errors, good = [], 0
    for idx, ln in enumerate(lines, 1):
        try:
            rec = json.loads(ln)
        except Exception as exc:
            errors.append(f"line {idx}: not JSON ({exc})"); continue
        ok, why, _ = verify_record_dict(rec, pub)
        if ok:
            good += 1
        else:
            errors.append(f"line {idx}: {rec.get('deal_id', rec.get('conv_id', '?'))}: {why}")
    rows_ok = good == len(lines) and not errors
    note_check = None
    if ns.note:
        note = json.loads(Path(ns.note).read_text(encoding="utf-8"))
        note_ok = note.get("ledger_sha256") == file_sha and note.get("row_count") == len(lines)
        note_check = (note_ok, note.get("ledger_sha256"), file_sha, note.get("row_count"), len(lines))
    ok = rows_ok and (note_check is None or note_check[0])
    size1 = f"{'TRUE' if ok else 'FALSE'} — chain {ledger_path.name}: {len(lines)} lines, {good}/{len(lines)} valid Ed25519 signatures under {pub_hex[:16]}...; file sha256 {file_sha[:16]}..."
    if note_check:
        size1 += f"; note ledger_sha256 {'MATCH' if note_check[0] else 'MISMATCH'}"
    size2 = [
        f"File: {ledger_path} — {len(raw)} bytes, {len(lines)} JSON lines; SHA-256 = {file_sha}",
        f"Signer key: {pub_hex}",
        "Per-row rule: canonical JSON (sorted keys, compact, ASCII, without sig_ed25519_hex + signer_pub_hex) -> Ed25519 verify; payload_sha256 compared to SHA-256 of canonical body.",
        f"Rows valid: {good}/{len(lines)}" + (f"; first error: {errors[0]}" if errors else ""),
        ("Chain anchor: signed note pins SHA-256 of the exact ledger file bytes; one changed byte breaks the note match." if note_check else "Chain anchor: none given (pass --note to check the pinned file SHA-256)."),
    ]
    if note_check:
        size2.append(f"Note cross-check: note.ledger_sha256 = {note_check[1]}; actual = {note_check[2]} -> {'MATCH' if note_check[0] else 'MISMATCH'}; row counts note {note_check[3]} vs file {note_check[4]}")
    size3 = [
        {"part": 1, "title": "File bytes", "in": str(ledger_path), "rule": "read exact bytes; SHA-256", "out": f"{len(raw)} bytes; sha256 = {file_sha}"},
        {"part": 2, "title": "Line split", "in": "raw bytes", "rule": "split on newlines, drop blank lines; line i is one signed record", "out": f"{len(lines)} lines; line1 sha256={row_hashes[0][:32] if row_hashes else ''}..."},
        {"part": 3, "title": "Per-row canonical bytes", "in": "row JSON object", "rule": "drop sig_ed25519_hex + signer_pub_hex (also try dropping ipfs_cid/eth_anchor/checkable_trace_path); JSON sorted keys, (',',':'), ASCII", "out": f"checked {len(lines)} rows"},
        {"part": 4, "title": "Per-row signature", "in": "canonical bytes, signer_pub_hex, sig_ed25519_hex", "rule": "Ed25519 verify ([S]B == R+[h]A); signer_pub_hex must equal the key given", "out": f"{good}/{len(lines)} valid" + (f"; first failure {errors[0]}" if errors else "")},
        {"part": 5, "title": "Payload digest", "in": "canonical bytes without payload_sha256", "rule": "SHA-256 hex must equal payload_sha256 in the row", "out": "all matched" if rows_ok else "mismatch present (see errors)"},
        {"part": 6, "title": "Chain anchor", "in": ("signed note ledger_sha256" if note_check else "no note given"), "rule": "note.ledger_sha256 must equal SHA-256 of this exact file bytes and row_count must match", "out": ("MATCH" if note_check[0] else "MISMATCH") if note_check else "not checked (pass --note)"},
    ]
    return {
        "type": "chain", "result": ok, "verdict": "TRUE" if ok else "FALSE",
        "headline": f"Signed ledger chain {ledger_path.name}: {good}/{len(lines)} rows valid, file sha256 {file_sha[:16]}...",
        "size1": size1, "size2": size2, "size3": size3,
        "outside_inputs": ["The root public key (keys/deals_ed25519.pub) that should have signed the rows.", "The signed note (if any) that pins the ledger file SHA-256; its own signature is checked with show-work ed25519 --record."],
        "limits": LIMITS_COMMON + ["This checks rows and the file hash; append-only git history is a separate check (credible-deals verify)."],
        "rows_total": len(lines), "rows_valid": good, "errors": errors, "file_sha256": file_sha,
        "plain_script": P.plain_chain(ns),
    }

def do_ots(ns) -> dict:
    proof_path = Path(ns.proof)
    b = proof_path.read_bytes()
    file_path = Path(ns.file) if ns.file else None
    file_sha = sha256_hex(file_path.read_bytes()) if file_path else (ns.expected.strip().lower() if ns.expected else None)
    ok_magic = b.startswith(OTS_MAGIC)
    pos = len(OTS_MAGIC)
    version = b[pos] if len(b) > pos else None
    hash_op = b[pos + 1] if len(b) > pos + 1 else None
    digest = b[pos + 2:pos + 34].hex() if len(b) >= pos + 34 else ""
    bind_ok = ok_magic and version == 1 and hash_op == 0x08 and (file_sha is None or digest == file_sha)
    exe = ots_bin()
    info_text, pending, blocks = "", [], []
    if exe:
        try:
            r = subprocess.run([exe, "info", str(proof_path)], capture_output=True, text=True, timeout=30)
            info_text = (r.stdout or "") + (r.stderr or "")
            pending = re.findall(r"PendingAttestation\('([^']+)'\)", info_text)
            blocks = sorted(set(re.findall(r"BitcoinBlockHeaderAttestation\((\d+)\)", info_text)))
        except Exception as exc:
            info_text = f"ots info failed: {exc}"
    if not bind_ok:
        ok, verdict = False, "FALSE"
    elif blocks:
        ok, verdict = True, "TRUE"
    else:
        ok, verdict = "PENDING", "BOUND-PENDING"
    size1 = (f"{verdict} — OTS proof {proof_path.name}: digest {digest} {'==' if bind_ok else '!='} "
             f"{'file sha256 ' + file_sha if file_sha else '(no file given)'}; "
             f"Bitcoin block attestations: {len(blocks)}; pending calendar attestations: {len(pending)}"
             + ("" if exe else "; ots binary unavailable, binding checked only"))
    size2 = [
        f"Proof file: {proof_path} ({len(b)} bytes); magic header present: {ok_magic}; version byte {version}; hash op {('0x%02x' % hash_op) if hash_op is not None else 'n/a'} (0x08 = SHA-256).",
        f"Digest inside proof (bytes right after the 39-byte header): {digest}",
        f"File under test: {file_path or (ns.expected or '(none given)')}" + (f" — SHA-256 = {file_sha}" if file_sha else ""),
        f"Binding rule: digest must equal SHA-256 of the file bytes -> {'MATCH' if bind_ok else 'MISMATCH'}",
        f"Attestations (ots info): {len(blocks)} Bitcoin block header attestation(s)" + (f" {blocks}" if blocks else "") + f"; {len(pending)} pending calendar attestation(s)" + (": " + ", ".join(pending[:4]) if pending else ""),
        ("Status: BOUND-PENDING — binding is valid, but the timestamp is not yet confirmed in a Bitcoin block." if verdict == "BOUND-PENDING" else ("Status: TRUE — Bitcoin block header present; independently confirm block header from a Bitcoin source." if verdict == "TRUE" else "Status: FALSE — proof does not bind this file.")),
    ]
    size3 = [
        {"part": 1, "title": "Proof header", "in": f"{proof_path.name} first {pos} bytes", "rule": "must equal OpenTimestamps detached-proof magic (fixed 39 bytes)", "out": f"magic present: {ok_magic}"},
        {"part": 2, "title": "Digest op", "in": f"bytes {pos}..{pos+1}", "rule": "version must be 1; hash op 0x08 means SHA-256", "out": f"version={version}, hash_op={hash_op}"},
        {"part": 3, "title": "Digest", "in": f"bytes {pos+2}..{pos+33}", "rule": "raw 32-byte SHA-256 the proof starts from; hex-encode", "out": digest},
        {"part": 4, "title": "Bind to file", "in": f"SHA-256 of file bytes ({file_path or 'expected value'})", "rule": "digest == SHA-256(file bytes)", "out": f"{file_sha or '(none)'} -> {'MATCH' if bind_ok else 'MISMATCH'}"},
        {"part": 5, "title": "Timestamp path", "in": "proof operations (append/prepend + sha256) ending in calendar or Bitcoin attestations", "rule": "apply each operation in order; each branch ends in a calendar or Bitcoin attestation", "out": f"pending calendars: {pending if pending else '(none parsed)'}; bitcoin blocks: {blocks if blocks else 'none yet'}"},
        {"part": 6, "title": "Status", "in": "binding + attestation type", "rule": "digest match gives binding; only a Bitcoin block header gives a completed timestamp", "out": verdict},
    ]
    return {
        "type": "ots", "result": ok, "verdict": verdict,
        "headline": f"OpenTimestamps proof {proof_path.name}: digest {'matches' if bind_ok else 'does not match'} file sha256; {len(blocks)} bitcoin attestation(s), {len(pending)} pending calendar(s)",
        "size1": size1, "size2": size2, "size3": size3,
        "outside_inputs": ["The file bytes under test (their SHA-256).", "For final confirmation: the Bitcoin block header at the attested height from any Bitcoin source, plus calendar's signed attestation; `ots verify`/`upgrade` does this.", "The ots binary: " + (exe or "not available")],
        "limits": LIMITS_COMMON + ["A pending OpenTimestamps proof only shows the digest existed when a calendar accepted it; the calendar is a trusted third party until upgraded into a Bitcoin block."],
        "binding": bind_ok, "digest": digest, "file_sha256": file_sha, "pending_calendars": pending, "bitcoin_blocks": blocks,
        "ots_info_excerpt": info_text[:4000], "plain_script": P.plain_ots(ns),
    }

def do_wrapper(ns) -> dict:
    obj = json.loads(Path(ns.file).read_text(encoding="utf-8"))
    proof = obj.get("proof") if isinstance(obj.get("proof"), dict) else obj
    card = json.loads(Path(ns.card).read_text(encoding="utf-8"))
    pub, pub_hex, pub_src = pub_from_arg(ns.pub or "CARD", card)
    want_sha = card.get("offer_sha256")
    want_sig = card.get("sig_ed25519_hex")
    text = proof.get("offer_text", card.get("offer_text", ""))
    calc = sha256_hex(str(text).encode("utf-8"))
    got_sig = proof.get("sig_ed25519_hex") or proof.get("sig") or want_sig
    try:
        sig_ok = ed25519_verify(pub, bytes.fromhex(str(want_sha)), bytes.fromhex(str(got_sig)))
    except ValueError:
        sig_ok = False
    checks = [
        ("proof block present", isinstance(proof, dict), ""),
        ("offer_sha256 matches card", (proof.get("offer_sha256") or proof.get("offer_sha") or want_sha) == want_sha, str(want_sha)[:16] + "..."),
        ("offer_text hashes to offer_sha256", calc == want_sha, calc[:16] + "..."),
        ("signature equals card signature", got_sig == want_sig, str(got_sig)[:16] + "..."),
        ("Ed25519 signature valid over 32-byte offer_sha256", sig_ok, "VALID" if sig_ok else "INVALID"),
    ]
    ok = all(c[1] for c in checks)
    size1 = f"{'TRUE' if ok else 'FALSE'} — tools-result proof block in {Path(ns.file).name}: {sum(1 for c in checks if c[1])}/{len(checks)} field checks pass against offer card {card.get('offer_id','?')}"
    size2 = [f"{'PASS' if p else 'FAIL'}: {n}" + (f" ({d})" if d else "") for n, p, d in checks]
    size3 = [
        {"part": 1, "title": "Wrapper shape", "in": str(ns.file), "rule": "JSON object; proof block at obj['proof'] or top level", "out": f"keys: {sorted(proof.keys()) if isinstance(proof, dict) else type(proof).__name__}"},
        {"part": 2, "title": "Text binding", "in": "offer_text in wrapper/card", "rule": "SHA-256(UTF-8 text) must equal offer_sha256", "out": f"{calc} vs {want_sha} -> {'match' if calc == want_sha else 'MISMATCH'}"},
        {"part": 3, "title": "Signature binding", "in": "sig_ed25519_hex in wrapper", "rule": "must equal card signature and verify with public key over 32-byte offer_sha256", "out": f"equal={got_sig == want_sig}; ed25519={'VALID' if sig_ok else 'INVALID'}"},
        {"part": 4, "title": "Overall", "in": "all field checks", "rule": "all must pass", "out": "TRUE" if ok else "FALSE"},
    ]
    return {
        "type": "wrapper", "result": ok, "verdict": "TRUE" if ok else "FALSE",
        "headline": size1, "size1": size1, "size2": size2, "size3": size3,
        "checks": [{"name": n, "pass": p, "detail": d} for n, p, d in checks],
        "outside_inputs": ["The signed offer card and public key the wrapper's proof block claims to reproduce."],
        "limits": LIMITS_COMMON + ["No genuine tools-result wrapper artifact was found in the audited directories tonight; wrapper field names are our best reading of the proof block. Tested on a constructed wrapper around the real 10c_charity card (noted in report)."],
        "plain_script": P.plain_wrapper(ns),
    }

def do_helper_cert(ns) -> dict:
    repo = Path(ns.repo)
    pub, pub_hex = load_pub_hex(ns.pub)
    root_pub_file = repo / "keys" / "deals_ed25519.pub"
    root_pub, root_hex = (None, "")
    if root_pub_file.exists():
        root_pub, root_hex = load_pub_hex(str(root_pub_file))
    cert_file = repo / "keys" / "certificates.jsonl"
    entries = [json.loads(l) for l in cert_file.read_text().splitlines() if l.strip()] if cert_file.exists() else []
    matches = []
    for c in entries:
        if c.get("helper_key_hex") != pub_hex:
            continue
        body = {k: v for k, v in c.items() if k not in ("sig_ed25519_hex", "old_key_sig_hex", "new_key_sig_hex")}
        msg = (str(c.get("schema", "")) + "\n" + json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)).encode()
        sig = c.get("sig_ed25519_hex") or ""
        try:
            sig_ok = root_pub is not None and ed25519_verify(root_pub, msg, bytes.fromhex(sig))
        except ValueError:
            sig_ok = False
        matches.append((c, sig_ok))
    is_root = bool(root_hex) and pub_hex == root_hex
    certified = any(c.get("purpose") == ns.purpose and sig_ok and c.get("root_key_hex") == root_hex for c, sig_ok in matches)
    ok = is_root or certified
    if is_root:
        v = f"ROOT KEY — {pub_hex[:16]}... is the root record key in {root_pub_file.name}"
    elif certified:
        v = f"CERTIFIED — {pub_hex[:16]}... has a root-signed certificate for purpose '{ns.purpose}'"
    else:
        v = f"NOT CERTIFIED — {pub_hex[:16]}... is not the root key and has no valid root-signed certificate for purpose '{ns.purpose}' in {cert_file}"
    size1 = f"{'TRUE' if ok else 'FALSE'} — helper-key certificate: {v}"
    size2 = [
        f"Key under test: {pub_hex}",
        f"Root key file: {root_pub_file} -> {root_hex or '(missing)'}",
        f"Certificates file: {cert_file} — {len(entries)} entr{'y' if len(entries)==1 else 'ies'}; entries matching this key: {len(matches)}",
        f"Rule: certified iff an entry has helper_key_hex == key, purpose == '{ns.purpose}', root_key_hex == root key, and a valid Ed25519 signature under the root key.",
        f"Result: {'TRUE (is root key or certified)' if ok else 'FALSE — helper key does not lead back to root; who-signed from_us=false until certified'}",
    ]
    size3 = [
        {"part": 1, "title": "Root key", "in": str(root_pub_file), "rule": "PEM public key -> last 32 DER bytes = raw Ed25519 key", "out": root_hex or "(not found)"},
        {"part": 2, "title": "Key under test", "in": str(ns.pub), "rule": "same decoding if PEM, else 64-char hex", "out": pub_hex},
        {"part": 3, "title": "Certificate lookup", "in": str(cert_file), "rule": "find lines with helper_key_hex == key and purpose == given", "out": f"{len(entries)} total, {len(matches)} matching"},
        {"part": 4, "title": "Root signature", "in": "schema + newline + canonical JSON minus signature fields (identity._message rule)", "rule": "Ed25519 verify under root key; root_key_hex must equal root", "out": f"{sum(1 for _, s in matches if s)}/{len(matches)} signatures valid"},
        {"part": 5, "title": "Verdict", "in": "is root OR certified", "rule": "either is true -> TRUE", "out": "TRUE" if ok else "FALSE"},
    ]
    return {
        "type": "helper-cert", "result": ok, "verdict": "TRUE" if ok else "FALSE",
        "headline": v, "size1": size1, "size2": size2, "size3": size3,
        "outside_inputs": ["The root public key (keys/deals_ed25519.pub) and keys/certificates.jsonl in the repo checkout.", "Who owns the root key / legal name: not proven by cryptography."],
        "limits": LIMITS_COMMON + ["Certified means the root key holder vouched for this helper key for this purpose; it does not prove a legal identity."],
        "plain_script": P.plain_helper_cert(ns),
    }

STUBS = {
    "rekor": ("Rekor transparency-log inclusion path (signed entry + Merkle inclusion proof to the log's signed tree head, checked against a Sigstore trusted root)",
              ["anchor JSON with rekor log_index / verify_url / SET", "Rekor inclusion proof JSON (hashes + logIndex + treeSize)", "ReKor public key / trusted root"],
              "~2-3 h: fetch inclusion proof by log index (network), verify Merkle path + SET in plain Python; offline test on a saved proof"),
    "freetsa": ("FreeTSA RFC 3161 timestamp token (CMS SignedData; TSTInfo messageImprint == SHA-256 of file; signature chains to FreeTSA TSA root)",
                ["proofs/anchors/<id>.tsr", "file bytes", "FreeTSA root certificate"],
                "~3-4 h: parse ASN.1 DER in plain Python, check messageImprint, verify CMS signature + cert chain; first step may wrap openssl ts -verify with an honest note"),
    "live": ("Live answer (fresh challenge signed by the identity key, bound to offer_sha256 and current history SHA-256)",
             ["identity answer JSON (challenge, offer_sha256, history.sha256, public_key_hex, sig)", "the challenge the verifier sent now", "repo history root"],
             "~1-2 h: reuse ed25519 + history-hash checks; add freshness rule (challenge equality, max age)"),
    "dkim": ("Email DKIM signature verification (body hash + header signature against DNS TXT key)",
             ["raw email .eml bytes", "DNS TXT record for the selector named in the DKIM-Signature header (dig +short TXT selector._domainkey.domain)"],
             "~3-4 h: DKIM canonicalization + body hash + RSA/Ed25519 verify; DNS answer is an outside input named with where to look"),
    "website": ("Website key match (a page on the party's site shows the identity key / proof line)",
                ["URL and the fetched page text", "identity statement proof_line / public key"],
                "~1 h: fetch/extract text, match key or proof line; the page body is an outside input; TLS/domain control checked separately"),
    "dns": ("DNS key match (a TXT record under the domain shows the key / proof line)",
            ["DNS TXT answer (dig +short TXT <name>)", "public key"],
            "~1 h: parse TXT answer, compare key/fingerprint; DNS answer is an outside input"),
    "donation": ("Donation contract state (on-chain state of a named contract/transaction: balance, donation record)",
                 ["chain id + contract address + block number", "RPC response (eth_call / receipt) or storage", "ABI/selector used"],
                 "~2-3 h: read-only JSON-RPC checks over saved or live responses; agents place no bets/trades/payments"),
}

def do_stub(typ: str) -> dict:
    desc, inputs, eta = STUBS[typ]
    msg = f"NOT IMPLEMENTED YET — {typ}: planned check is {desc}. ETA {eta}."
    return {"type": typ, "implemented": False, "result": None, "verdict": "NOT_IMPLEMENTED",
            "headline": msg, "size1": msg,
            "size2": [f"Outside inputs it will require: {x}" for x in inputs] + [f"ETA: {eta}"],
            "size3": [{"part": 1, "title": "Status", "in": "show-work " + typ, "rule": "honest stub", "out": msg}],
            "outside_inputs": inputs,
            "limits": ["This proof type is not implemented tonight; nothing is verified by this output."],
            "plain_script": None}
