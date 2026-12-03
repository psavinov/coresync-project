"""`python -m scripts.seed_roles` (run from backend/src): create or update the built-in roles (I-07.04).

Idempotent and safe to re-run: roles an admin has edited keep their values and only gain new features. Migration
0031 runs the same seed, so this is only needed after changing `rbac/seed.ROLE_MATRIX` without a new migration.
"""
import argparse
import sys

from rbac.seed import seed


def main(argv=None, db=None, out=print):
    argparse.ArgumentParser(prog="python -m scripts.seed_roles", description=__doc__.splitlines()[0]).parse_args(argv)
    if db is None:
        from scripts._db import connect
        db = connect()
    report = seed(db)
    for key in ("created", "updated", "unchanged"):
        out(f"{key}: {', '.join(report[key]) or '-'}")
    out(f"settings: {report['settings']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
