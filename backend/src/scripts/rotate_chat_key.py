"""`python -m scripts.rotate_chat_key` (run from backend/src): re-wrap chat data keys under the current key (I-13.19).

Rotation: set the new `CHAT_ENCRYPTION_KEY`, move the old value to `CHAT_ENCRYPTION_KEY_PREVIOUS`, restart, run this
(also encrypts any plaintext row left from before migration 0049), then remove `CHAT_ENCRYPTION_KEY_PREVIOUS`. Only
the small wrapped data keys change; message ciphertexts are left as they are. Idempotent: a second run reports zeros.
"""
import argparse
import sys

from util.field_crypto import chat_keyring, encrypt_chat


def main(argv=None, db=None, config=None, out=print):
    argparse.ArgumentParser(prog="python -m scripts.rotate_chat_key", description=__doc__.splitlines()[0]).parse_args(argv)
    if config is None:
        from config import load_config
        config = load_config()
    if db is None:
        from scripts._db import connect
        db = connect()
    ring = chat_keyring(config)
    counts = encrypt_chat(db, ring)
    out(f"Current key {ring.current_kid}: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in counts.items()) + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
