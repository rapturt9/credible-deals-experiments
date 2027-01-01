"""Shared helpers for show-work (stdlib + pure-Python Ed25519 only)."""
from __future__ import annotations
import base64, hashlib, json, os, shutil
from pathlib import Path
from .ed25519_pure import verify as ed25519_verify

OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
SIG_EXCLUDE = ("sig_ed25519_hex", "signer_pub_hex")
POST_SIGN = ("ipfs_cid", "eth_anchor", "checkable_trace_path")
DEFAULT_OTS = os.environ.get("OTS_BIN", "ots")
L = 2 ** 252 + 27742317777372353535851937790883648493

LIMITS_COMMON = [
    "show-work runs the check itself; it does not hand-check every arithmetic step.",
    "Sizes 2 and 3 show picked, reproducible steps and the deciding numbers; they show consistency, not a complete manual derivation.",
    "Full SHA-256 is 64 rounds per 512-bit block and full Ed25519 point arithmetic has ~256 point additions; a model reading those digits can slip. Run the emitted --plain-script, which does the whole check in code.",
]

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical_json_bytes(obj: dict, exclude=SIG_EXCLUDE) -> bytes:
    clean = {k: v for k, v in obj.items() if k not in exclude}
    return json.dumps(clean, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")

def _pem_or_hex_to_raw(txt: str) -> bytes:
    if "BEGIN PUBLIC KEY" in txt:
        der = base64.b64decode("".join(l for l in txt.splitlines() if not l.startswith("-----")))
        return der[-32:]
    b = bytes.fromhex(txt)
    if len(b) != 32:
        raise ValueError("raw public key must be 32 bytes")
    return b

def load_pub_hex(value: str) -> tuple[bytes, str]:
    p = Path(value)
    if p.exists():
        raw = p.read_bytes()
        b = _pem_or_hex_to_raw(raw.decode("utf-8", errors="ignore").strip())
        return b, b.hex()
    b = _pem_or_hex_to_raw(value.strip())
    return b, b.hex()

def pub_from_arg(arg: str, obj: dict | None = None, fallback_key: str = "offer_public_key_hex") -> tuple[bytes, str, str]:
    up = arg.upper()
    if up == "CARD" and obj is not None:
        h = str(obj.get(fallback_key) or "")
        return bytes.fromhex(h), h, "card." + fallback_key
    if up == "RECORD" and obj is not None:
        h = str(obj.get("signer_pub_hex") or "")
        return bytes.fromhex(h), h, "record.signer_pub_hex"
    b, h = load_pub_hex(arg)
    return b, h, arg

def ots_bin() -> str | None:
    cand = os.environ.get("OTS_BIN", "")
    if cand and Path(cand).exists():
        return cand
    if Path(DEFAULT_OTS).exists():
        return DEFAULT_OTS
    return shutil.which("ots")

def verify_record_dict(rec: dict, pub: bytes) -> tuple[bool, str, dict | None]:
    sig_hex = rec.get("sig_ed25519_hex")
    signer_pub = rec.get("signer_pub_hex")
    if not sig_hex or not signer_pub:
        return False, "missing sig_ed25519_hex or signer_pub_hex", None
    if signer_pub != pub.hex():
        return False, f"signer_pub_hex mismatch ({signer_pub[:16]}... != {pub.hex()[:16]}...)", None
    candidates = [rec]
    if any(k in rec for k in ("ipfs_cid", "eth_anchor")):
        candidates.append({k: v for k, v in rec.items() if k not in ("ipfs_cid", "eth_anchor")})
    if any(k in rec for k in POST_SIGN):
        candidates.append({k: v for k, v in rec.items() if k not in POST_SIGN})
    verified = None
    try:
        sig = bytes.fromhex(sig_hex)
    except ValueError:
        return False, "sig_ed25519_hex is not hex", None
    for cand in candidates:
        if ed25519_verify(pub, canonical_json_bytes(cand), sig):
            verified = cand
            break
    if verified is None:
        return False, "Ed25519 signature invalid over canonical JSON", None
    if "payload_sha256" in verified:
        body = {k: v for k, v in verified.items() if k not in ("payload_sha256",) + SIG_EXCLUDE}
        actual = sha256_hex(canonical_json_bytes(body))
        if verified["payload_sha256"] != actual:
            return False, f"payload_sha256 mismatch (recorded {verified['payload_sha256'][:16]}... computed {actual[:16]}...)", verified
    return True, "ok", verified

PURE_SNIPPET_HEADER = "import base64, hashlib, json, sys\n\n# --- pure-Python Ed25519 verify (RFC 8032), stdlib only ---\n"
def pure_source() -> str:
    return (Path(__file__).resolve().parent / "ed25519_pure.py").read_text(encoding="utf-8")
