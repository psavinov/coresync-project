"""Encrypt chat message bodies and conversation previews written before I-13.19 (envelope AES-GCM,
`util.field_crypto`). Loads the app config for the key only when there is plaintext to encrypt. Idempotent."""
import logging

log = logging.getLogger(__name__)


def up(db, config=None):
    if not (db.messages.find_one({"body": {"$exists": True}}, {"_id": 1})
            or db.conversations.find_one({"last_message_preview": {"$exists": True}}, {"_id": 1})):
        return
    from util.field_crypto import chat_keyring, encrypt_chat
    if config is None:
        from config import load_config
        config = load_config()
    log.info("Encrypted chat rows: %s", encrypt_chat(db, chat_keyring(config)))


def down(db):
    """Keep the ciphertext: decrypting back into the database would undo the point of the migration."""
