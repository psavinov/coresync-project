"""Opaque signed references to other users (I-06.02, plans/06 §6.4 `candidate_ref` / `user_ref`).

Before an invite is accepted the API never shows a raw user id. Cards, invites and block buttons carry a ref instead:

    ref = base64url(nonce ‖ AES-256-GCM(key, nonce, "<expires>:<target id>", aad="<kind>:<viewer id>"))

* **Encrypted, not just signed**: an HMAC token would still carry the target id in readable form.
* **Bound to the viewer**: the viewer id is authenticated data, so a ref copied to another account doesn't open
  (`verify` with another viewer fails exactly like a forged one). The viewer id is not inside the ref.
* **Bound to its kind**: a `candidate` ref can't be used where a `user` ref is expected, and the other way round.
* **Expires** (`DEFAULT_TTL`, absolute deadline inside the ciphertext).
* **Random nonce**: the same target gets a different ref each time, so refs can't be compared to track someone.
* Key = HKDF-SHA256(SECRET_KEY, info "coresync social ref v1"); refs made with SECRET_KEY_PREVIOUS still verify
  during a rotation (docs/runbooks/secret-rotation.md).

`verify` returns the target id or None; callers answer None with the same 404 as an unknown user (no oracle).
"""
import base64
import os
import binascii
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from flask import current_app

KINDS = ("candidate", "user")
DEFAULT_TTL = 7 * 24 * 3600
NONCE_BYTES = 12
MAX_REF_LENGTH = 200
_INFO = b"coresync social ref v1"


def _key(secret):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_INFO).derive(secret.encode())


def _secrets():
    config = current_app.config
    return [s for s in (config["secret_key"], config.get("secret_key_previous")) if s]


def _aad(kind, viewer_id):
    if kind not in KINDS:
        raise ValueError(f"unknown ref kind {kind!r}")
    if not viewer_id:
        raise ValueError("a ref needs a viewer")
    return f"{kind}:{viewer_id}".encode()


def make_ref(viewer_id, target_id, kind="candidate", ttl=DEFAULT_TTL, now=None):
    if not target_id or ":" in target_id or target_id == viewer_id:
        raise ValueError("bad ref target")

    nonce = os.urandom(NONCE_BYTES)
    expires = int((now if now is not None else time.time()) + ttl)
    sealed = AESGCM(_key(_secrets()[0])).encrypt(nonce, f"{expires}:{target_id}".encode(), _aad(kind, viewer_id))
    return base64.urlsafe_b64encode(nonce + sealed).rstrip(b"=").decode()


def verify(ref, viewer_id, kind="candidate", now=None):
    """The target user id, or None (malformed, forged, someone else's, wrong kind, or expired)."""
    if not isinstance(ref, str) or not ref or len(ref) > MAX_REF_LENGTH or not viewer_id:
        return None
    try:
        raw = base64.urlsafe_b64decode(ref + "=" * (-len(ref) % 4))
    except (binascii.Error, ValueError):
        return None
    if len(raw) <= NONCE_BYTES + 16:
        return None
    aad = _aad(kind, viewer_id)
    for secret in _secrets():
        try:
            plain = AESGCM(_key(secret)).decrypt(raw[:NONCE_BYTES], raw[NONCE_BYTES:], aad).decode()
        except InvalidTag:
            continue
        expires, _, target = plain.partition(":")
        if not expires.isdigit() or not target:
            return None
        return target if int(expires) > (now if now is not None else time.time()) else None
    return None
