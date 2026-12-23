"""Web Push message encryption (RFC 8291, `aes128gcm` of RFC 8188) and VAPID (RFC 8292), on `cryptography` and PyJWT.

Pure functions, no I/O. The browser's push service relays the body but can't read it: only the browser that made the
subscription holds the private key.
"""
import base64
import os
import struct
import time
from urllib.parse import urlsplit

import jwt
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

CURVE = ec.SECP256R1()
RECORD_SIZE = 4096
MAX_PLAINTEXT = 3993                 # what every push service accepts (RFC 8291 §4: a 4096-byte body)
VAPID_LIFETIME_SECONDS = 12 * 3600   # at most 24 h (RFC 8292 §2)


def b64decode(text):
    """base64url with or without padding; ValueError on anything else."""
    raw = text.encode("ascii").rstrip(b"=")
    return base64.b64decode(raw + b"=" * (-len(raw) % 4), altchars=b"-_", validate=True)


def b64encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def load_private_key(text):
    """A P-256 private key from its base64url 32-byte form (what `scripts.vapid_keys` prints)."""
    raw = b64decode(text)
    if len(raw) != 32:
        raise ValueError("a VAPID private key is 32 bytes in base64url")
    return ec.derive_private_key(int.from_bytes(raw, "big"), CURVE)


def public_bytes(key):
    """The uncompressed 65-byte point of a private or public key."""
    public = key.public_key() if isinstance(key, ec.EllipticCurvePrivateKey) else key
    return public.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def load_public_key(text):
    """A browser's `p256dh`; ValueError when it isn't a point on the curve."""
    return ec.EllipticCurvePublicKey.from_encoded_point(CURVE, b64decode(text))


def _hmac(key, data):
    mac = hmac.HMAC(key, hashes.SHA256())
    mac.update(data)
    return mac.finalize()


def encrypt(plaintext, p256dh, auth, salt=None, sender_key=None):
    """The `aes128gcm` body for one subscription. `salt` and `sender_key` are random except in the RFC's test vector."""
    if len(plaintext) > MAX_PLAINTEXT:
        raise ValueError("the push message is too long")
    receiver = load_public_key(p256dh)
    sender_key = sender_key or ec.generate_private_key(CURVE)
    salt = salt or os.urandom(16)
    sender_public = public_bytes(sender_key)
    # RFC 8291 §3.4: the shared secret, bound to both public keys and the subscription's auth secret
    prk_key = _hmac(b64decode(auth), sender_key.exchange(ec.ECDH(), receiver))
    ikm = _hmac(prk_key, b"WebPush: info\x00" + public_bytes(receiver) + sender_public + b"\x01")
    prk = _hmac(salt, ikm)
    key = _hmac(prk, b"Content-Encoding: aes128gcm\x00\x01")[:16]
    nonce = _hmac(prk, b"Content-Encoding: nonce\x00\x01")[:12]
    header = salt + struct.pack("!IB", RECORD_SIZE, len(sender_public)) + sender_public
    return header + AESGCM(key).encrypt(nonce, plaintext + b"\x02", None)       # \x02 = the last (only) record


def vapid_authorization(endpoint, private_key, subject, now=None):
    """The `Authorization` header that identifies this server to the push service."""
    parts = urlsplit(endpoint)
    claims = {"aud": f"{parts.scheme}://{parts.netloc}", "exp": int(now or time.time()) + VAPID_LIFETIME_SECONDS, "sub": subject}
    token = jwt.encode(claims, private_key, algorithm="ES256")
    return f"vapid t={token}, k={b64encode(public_bytes(private_key))}"
