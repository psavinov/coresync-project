"""`python -m scripts.rotate_webhook_key` (run from backend/src): re-wrap webhook signing secrets under the current key (SF-025).

Rotation: set the new `WEBHOOK_ENCRYPTION_KEY`, move the old value to `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` (or, if no
dedicated key was set yet, the old `SECRET_KEY` stays readable through `SECRET_KEY_PREVIOUS`), restart API and
workers, run this, then remove `WEBHOOK_ENCRYPTION_KEY_PREVIOUS`. The signing secrets themselves don't change, so
receivers need nothing. Idempotent: a second run re-wraps nothing.
"""
import argparse
import sys

from webhooks.service import keyring, rewrap_secrets


def main(argv=None, db=None, config=None, out=print):
    argparse.ArgumentParser(prog="python -m scripts.rotate_webhook_key", description=__doc__.splitlines()[0]).parse_args(argv)
    if config is None:
        from config import load_config
        config = load_config()
    if db is None:
        from scripts._db import connect
        db = connect()
    ring = keyring(config)
    counts = rewrap_secrets(db, ring)
    out(f"Current key {ring.current_kid}: re-wrapped {counts['rewrapped']}, already current {counts['current']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
