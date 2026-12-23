"""`python -m scripts.vapid_keys` (run from backend/src): a new Web Push key pair (I-11.15).

Prints `VAPID_PRIVATE_KEY=…` for the environment of the API and the workers, and the public key for reference (the app
reads it from `GET /api/v1/push/config`). Nothing is stored. Changing the key later makes every browser subscribe
again on its next visit (docs/runbooks/secret-rotation.md).
"""
import argparse
import sys

from cryptography.hazmat.primitives.asymmetric import ec

from web_push.crypto import CURVE, b64encode, public_bytes


def main(argv=None, out=print):
    argparse.ArgumentParser(prog="python -m scripts.vapid_keys", description=__doc__.splitlines()[0]).parse_args(argv)
    key = ec.generate_private_key(CURVE)
    out(f"VAPID_PRIVATE_KEY={b64encode(key.private_numbers().private_value.to_bytes(32, 'big'))}")
    out(f"# public key: {b64encode(public_bytes(key))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
