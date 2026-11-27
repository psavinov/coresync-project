"""Deletion ledger (I-12.14, plans/12 §12.7): deleted accounts stay deleted after a backup is restored.

Every account erasure (user request or retention) records `{_id: sha256("deletion-ledger:" + user_id), deleted_at}`.
Only the one-way hash is kept, so the ledger itself holds no user id (I-05.09 erasure: nothing points at the user).
After a restore, `reapply()` hashes every restored user id and erases the accounts found in the ledger again.
Entries expire after KEEP_DAYS, longer than any backup is kept.

restore.sh saves the live ledger before restoring (an old dump has an older ledger), merges it back, then runs
`python -m util.deletion_ledger reapply`.
"""
import argparse
import hashlib
import sys

from util.time_util import utcnow

COLLECTION = "deletion_ledger"
KEEP_DAYS = 400


def entry_id(user_id):
    return hashlib.sha256(f"deletion-ledger:{user_id}".encode()).hexdigest()


def record(db, user_id, reason="request", now=None):
    now = now or utcnow()
    db[COLLECTION].update_one({"_id": entry_id(user_id)},
                              {"$setOnInsert": {"deleted_at": now, "reason": reason}}, upsert=True)


def reapply(db, secret_key, previous_secret_key=None):
    """Erase every restored account that the ledger says was deleted. Returns the number of accounts erased."""
    from util.account_deletion import erase_user_data
    ledger = {doc["_id"] for doc in db[COLLECTION].find({}, {"_id": 1})}
    if not ledger:
        return 0
    erased = 0
    for user in db.users.find({}, {"_id": 1}):
        if entry_id(user["_id"]) in ledger:
            db.users.delete_one({"_id": user["_id"]})
            erase_user_data(db, user["_id"], secret_key, previous_secret_key, reason="restore")
            erased += 1
    return erased


def main(argv=None, db=None, config=None):
    parser = argparse.ArgumentParser(prog="python -m util.deletion_ledger")
    parser.add_argument("command", choices=["reapply", "count"])
    args = parser.parse_args(argv)
    if db is None or config is None:
        from pymongo import MongoClient
        from config import load_config
        config = load_config()
        db = MongoClient(config["mongo_uri"], serverSelectionTimeoutMS=int(config.get("mongo_timeout_ms", 5000)))[
            config["database_name"]]
    if args.command == "count":
        print(db[COLLECTION].count_documents({}))
        return 0
    erased = reapply(db, config["secret_key"], config.get("secret_key_previous"))
    print(f"Deletion ledger re-applied: {erased} account(s) erased again.")
    return 0


if __name__ == "__main__":   # pragma: no cover
    sys.exit(main())


