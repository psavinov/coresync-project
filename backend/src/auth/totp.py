"""TOTP (RFC 6238, as used by authenticator apps): HMAC-SHA1, 30-second steps, 6 digits (I-13.04).

Kept in-house (a few lines of the standard library) instead of adding a dependency; checked against the RFC 6238
test vectors in test/test_totp.py.
"""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote, urlencode

STEP_SECONDS = 30
DIGITS = 6
# Accept the previous and the next code too: phone clocks drift and people type slowly.
WINDOW = 1


def generate_secret():
    """160 random bits, base32 without padding (what authenticator apps expect)."""
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def _key(secret):
    secret = secret.strip().replace(" ", "").upper()
    return base64.b32decode(secret + "=" * (-len(secret) % 8))


def hotp(secret, counter, digits=DIGITS, digest=hashlib.sha1):
    mac = hmac.new(_key(secret) if isinstance(secret, str) else secret, struct.pack(">Q", counter), digest).digest()
    offset = mac[-1] & 0x0F
    code = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % 10 ** digits).zfill(digits)


def step_at(now=None):
    return int((time.time() if now is None else now) // STEP_SECONDS)


def verify(secret, code, now=None, last_step=None, window=WINDOW):
    """The matching time step, or None. A step at or before `last_step` is refused (no replay of a used code)."""
    code = (code or "").strip().replace(" ", "")
    if len(code) != DIGITS or not code.isdigit():
        return None
    current = step_at(now)
    for step in range(current - window, current + window + 1):
        if last_step is not None and step <= last_step:
            continue
        if hmac.compare_digest(hotp(secret, step), code):
            return step
    return None


def otpauth_uri(secret, account, issuer="CoreSync"):
    """`otpauth://totp/…` for the QR code; `account` is shown in the app next to the issuer."""
    label = quote(f"{issuer}:{account}", safe="")
    query = urlencode({"secret": secret, "issuer": issuer, "algorithm": "SHA1", "digits": DIGITS,
                       "period": STEP_SECONDS})
    return f"otpauth://totp/{label}?{query}"
