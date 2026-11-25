"""CLI: `python -m migrations status|upgrade [--to VERSION]|downgrade VERSION` (run from backend/src)."""
import argparse
import logging
import sys

from pymongo import MongoClient

from config import load_config
from migrations.runner import MigrationRunner


def main(argv=None, db=None):
    parser = argparse.ArgumentParser(prog="python -m migrations")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    up = sub.add_parser("upgrade")
    up.add_argument("--to", dest="target")
    down = sub.add_parser("downgrade")
    down.add_argument("version")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if db is None:
        config = load_config()
        client = MongoClient(config["mongo_uri"], serverSelectionTimeoutMS=int(config.get("mongo_timeout_ms", 5000)))
        db = client.get_database(config["database_name"])
    runner = MigrationRunner(db)

    if args.command == "status":
        for version, done in runner.status():
            print(f"[{'x' if done else ' '}] {version}")
    elif args.command == "upgrade":
        applied = runner.upgrade(args.target)
        print(f"Applied {len(applied)} migration(s)" + (f": {', '.join(applied)}" if applied else "."))
    else:
        runner.downgrade(args.version)
        print(f"Reverted {args.version}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
