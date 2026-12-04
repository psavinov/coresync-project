"""Envelope encryption for private text fields: chat messages and their previews (I-13.19, plans/13 §13.3).

Every value gets its own random 256-bit data key; the text is sealed with AES-GCM under that data key, and the data
key is sealed (wrapped) with AES-GCM under the key-encryption key (KEK) from config. A stored value is one string:

    enc1.<kid>.<base64url(nonce + wrapped data key)>.<base64url(nonce + ciphertext)>

`kid` names the KEK (first 8 hex characters of its SHA-256), so decryption picks the right key without trying them
all. `aad` binds a ciphertext to its record (e.g. `message:<id>`): a value copied onto another document won't open.

Keys (`chat_keyring`): `CHAT_ENCRYPTION_KEY` (default: derived from `SECRET_KEY`) encrypts; `CHAT_ENCRYPTION_KEY_PREVIOUS`,
`SECRET_KEY_PREVIOUS` and `SECRET_KEY` still decrypt. Rotating means: set the new key, move the old one to
`CHAT_ENCRYPTION_KEY_PREVIOUS`, run `python -m scripts.rotate_chat_key` (only re-wraps the data keys; the message
ciphertexts stay as they are), then drop the previous key. A later KMS only has to replace how the KEK is obtained.
"""
import base64
import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PREFIX = "enc1"
NONCE = 12


class DecryptionError(ValueError):
    """The value is malformed, or no configured key opens it (wrong key, wrong record, tampering)."""


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _derive(material, purpose):
    return hashlib.sha256(f"coresync-{purpose}-v1:{material}".encode()).digest()


def is_encrypted(value):
    return isinstance(value, str) and value.startswith(PREFIX + ".")


class Keyring:
    def __init__(self, materials, purpose):
        materials = [m for i, m in enumerate(materials) if m and m not in materials[:i]]
        if not materials:
            raise ValueError("no key material configured")
        self.purpose = purpose
        self._keks = {}
        for material in materials:
            kek = _derive(material, purpose)
            self._keks.setdefault(hashlib.sha256(kek).hexdigest()[:8], kek)
        self.current_kid = next(iter(self._keks))
        self._hmac_key = _derive(materials[0], purpose + "-hmac")

    def encrypt(self, plaintext, aad):
        aad = aad.encode()
        data_key, n1, n2 = AESGCM.generate_key(bit_length=256), os.urandom(NONCE), os.urandom(NONCE)
        sealed = AESGCM(data_key).encrypt(n1, plaintext.encode(), aad)
        wrapped = AESGCM(self._keks[self.current_kid]).encrypt(n2, data_key, self.current_kid.encode() + aad)
        return f"{PREFIX}.{self.current_kid}.{_b64(n2 + wrapped)}.{_b64(n1 + sealed)}"

    def _parts(self, token, aad):
        try:
            prefix, kid, wrapped, sealed = token.split(".")
            if prefix != PREFIX or kid not in self._keks:
                raise ValueError
            wrapped, sealed = _unb64(wrapped), _unb64(sealed)
            data_key = AESGCM(self._keks[kid]).decrypt(wrapped[:NONCE], wrapped[NONCE:], kid.encode() + aad.encode())
            return kid, data_key, sealed
        except Exception as exc:
            raise DecryptionError("can't decrypt this value with the configured keys") from exc

    def decrypt(self, token, aad):
        _, data_key, sealed = self._parts(token, aad)
        try:
            return AESGCM(data_key).decrypt(sealed[:NONCE], sealed[NONCE:], aad.encode()).decode()
        except Exception as exc:
            raise DecryptionError("can't decrypt this value with the configured keys") from exc

    def rewrap(self, token, aad):
        """The same value with its data key wrapped by the current KEK; None when it already is."""
        kid, data_key, sealed = self._parts(token, aad)
        if kid == self.current_kid:
            return None
        n2 = os.urandom(NONCE)
        wrapped = AESGCM(self._keks[self.current_kid]).encrypt(n2, data_key, self.current_kid.encode() + aad.encode())
        return f"{PREFIX}.{self.current_kid}.{_b64(n2 + wrapped)}.{_b64(sealed)}"

    def needs_rewrap(self, token):
        return not is_encrypted(token) or token.split(".", 2)[1] != self.current_kid

    def mac(self, text):
        """Keyed hash for equality checks on private text (spam fingerprints) that a dump can't brute-force."""
        return hmac.new(self._hmac_key, text.encode(), hashlib.sha256).hexdigest()


def chat_keyring(config=None):
    if config is None:
        from flask import current_app
        config = current_app.config
    materials = [config.get("chat_encryption_key") or config.get("secret_key"), config.get("chat_encryption_key_previous"),
                 config.get("secret_key_previous"), config.get("secret_key")]
    return Keyring(materials, "chat")


# --- chat records -------------------------------------------------------------------------------------------------

def message_aad(message_id):
    return f"message:{message_id}"


def preview_aad(conversation_id):
    return f"preview:{conversation_id}"


def message_body(doc, ring=None):
    """A message's text; also reads rows written before encryption (plain `body`) until migration 0049 ran."""
    if doc.get("body_enc"):
        return (ring or chat_keyring()).decrypt(doc["body_enc"], message_aad(doc["_id"]))
    return doc.get("body")


def conversation_preview(doc, ring=None):
    if doc.get("last_message_preview_enc"):
        return (ring or chat_keyring()).decrypt(doc["last_message_preview_enc"], preview_aad(doc["_id"]))
    return doc.get("last_message_preview")


def encrypt_chat(db, ring, batch=500):
    """Encrypts plaintext chat rows and re-wraps rows under an older key. Idempotent; returns counts."""
    from pymongo import UpdateMany   # by _id; UpdateOne sends `sort`, which mongomock rejects
    from social import CONVERSATIONS, MESSAGES
    counts = {"messages_encrypted": 0, "messages_rewrapped": 0, "previews_encrypted": 0, "previews_rewrapped": 0}
    jobs = ((MESSAGES, "body", "body_enc", message_aad, "messages"),
            (CONVERSATIONS, "last_message_preview", "last_message_preview_enc", preview_aad, "previews"))
    for collection, plain, enc, aad, label in jobs:
        ops = []
        query = {"$or": [{plain: {"$exists": True}}, {enc: {"$exists": True}}]}
        for doc in db[collection].find(query, {plain: 1, enc: 1}):
            if doc.get(enc) and plain not in doc and not ring.needs_rewrap(doc[enc]):
                continue
            if doc.get(enc):
                token = ring.rewrap(doc[enc], aad(doc["_id"]))
                counts[f"{label}_rewrapped"] += token is not None
            elif doc.get(plain) is not None:
                token = ring.encrypt(doc[plain], aad(doc["_id"]))
                counts[f"{label}_encrypted"] += 1
            else:
                token = None
            update = {"$unset": {plain: ""}} if plain in doc else {}
            if token:
                update["$set"] = {enc: token}
            if update:
                ops.append(UpdateMany({"_id": doc["_id"]}, update))
            if len(ops) >= batch:
                db[collection].bulk_write(ops, ordered=False)
                ops = []
        if ops:
            db[collection].bulk_write(ops, ordered=False)
    return counts
