"""CLI: `python -m db.check_indexes [--fix]` (run from backend/src). Runbook: docs/runbooks/index-failure.md (I-12.20).

Lists every index from db/indexes.py that is missing on the database (the API only logs a warning at start-up);
`--fix` creates them. Exit status 1 when something is (still) missing, so it can gate a deploy.
"""
import argparse
import sys

from pymongo import MongoClient

from config import load_config
from db.indexes import create_indexes, missing_indexes


def main(argv=None, db=None, out=print):
    parser = argparse.ArgumentParser(prog="python -m db.check_indexes")
    parser.add_argument("--fix", action="store_true", help="create the missing indexes")
    args = parser.parse_args(argv)
    if db is None:
        config = load_config()
        db = MongoClient(config["mongo_uri"], serverSelectionTimeoutMS=5000)[config["database_name"]]

    missing = missing_indexes(db)
    for collection, keys, options in missing:
        out(f"missing: {collection} {dict(keys)} {options.get('name', '')}".rstrip())
    if missing and args.fix:
        create_indexes(db, missing)       # a unique index on duplicate data raises: see the runbook
        missing = missing_indexes(db)
        out(f"created; still missing: {len(missing)}")
    if not missing:
        out("all expected indexes exist")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
