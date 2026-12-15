"""Report broken references between collections (BR-03; see util/consistency.py).

    cd backend/src && ../.venv/bin/python -m scripts.consistency_check     # JSON on stdout; exit 1 if anything found
"""
import json
import sys

from scripts._db import connect
from util.consistency import run_checks


def main():
    found = run_checks(connect())
    print(json.dumps(found, indent=2, sort_keys=True))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
