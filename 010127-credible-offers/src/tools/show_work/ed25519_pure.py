"""Small pure-Python Ed25519 signature verification (RFC 8032), stdlib only.

Used by show-work so the tool and the emitted plain-Python scripts need no
third-party library. Not constant-time; only for checking public signatures.
"""
import hashlib

q = 2 ** 255 - 19
l = 2 ** 252 + 27742317777372353535851937790883648493
d = (-121665 * pow(121666, q - 2, q)) % q
I = pow(2, (q - 1) // 4, q)


def _inv(x):
    return pow(x, q - 2, q)


def _xrecover(y):
    xx = (y * y - 1) * _inv(d * y * y + 1) % q
    x = pow(xx, (q + 3) // 8, q)
    if (x * x - xx) % q:
        x = (x * I) % q
    if x % 2:
        x = q - x
    return x


By = 4 * _inv(5) % q
Bx = _xrecover(By)
B = (Bx, By)


def _edwards(P, Q):
    x1, y1 = P
    x2, y2 = Q
    x3 = (x1 * y2 + x2 * y1) * _inv(1 + d * x1 * x2 * y1 * y2 % q) % q
    y3 = (y1 * y2 + x1 * x2) * _inv(1 - d * x1 * x2 * y1 * y2 % q) % q
    return (x3, y3)


def _scalarmult(P, e):
    Q = (0, 1)
    R = P
    while e:
        if e & 1:
            Q = _edwards(Q, R)
        R = _edwards(R, R)
        e >>= 1
    return Q


def _decodepoint(s):
    if len(s) != 32:
        raise ValueError("point must be 32 bytes")
    y = int.from_bytes(s, "little") & ((1 << 255) - 1)
    x = _xrecover(y)
    if (x & 1) != (s[31] >> 7):
        x = q - x
    pt = (x, y)
    if (y * y - x * x - 1 - d * x * x * y * y) % q:
        raise ValueError("point not on curve")
    return pt


def verify(pub_bytes: bytes, message: bytes, sig: bytes) -> bool:
    """Return True iff sig is a valid Ed25519 signature over message under pub_bytes."""
    if len(pub_bytes) != 32 or len(sig) != 64:
        return False
    try:
        A = _decodepoint(pub_bytes)
        R = _decodepoint(sig[:32])
        S = int.from_bytes(sig[32:], "little")
        if S >= l:
            return False
        h = int.from_bytes(hashlib.sha512(sig[:32] + pub_bytes + message).digest(), "little") % l
        return _scalarmult(B, S) == _edwards(R, _scalarmult(A, h))
    except Exception:
        return False
