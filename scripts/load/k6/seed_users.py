"""Seed throwaway password users for the k6 baseline (I-12.18). Runs in the `loadtest` container (coresync-api image)
of scripts/load/run_k6.sh and prints {"password": …, "users": [{"id", "email"}]} as JSON on stdout.
Their values, goals, actions and check-ins are created through the API by the k6 script's setup()."""
import argparse
import datetime
import json
import os
import secrets
import uuid

import bcrypt
from pymongo import MongoClient


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=20)
    args = ap.parse_args()
    db = MongoClient(os.environ["MONGO_URI"])[os.environ["DATABASE_NAME"]]
    run = uuid.uuid4().hex[:8]
    password = secrets.token_urlsafe(18)
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()   # same cost as sign-up
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    users = [{"_id": f"k6-{run}-{i}", "name": "Load", "email": f"k6-{run}-{i}@example.invalid", "password": hashed,
              "source": "CORESYNC", "agreed_with_terms": True, "subscribed_to_news": False, "language": "en",
              "create_date": now, "last_modified_date": now} for i in range(args.users)]
    db.users.insert_many(users)
    print(json.dumps({"run": run, "password": password, "users": [{"id": u["_id"], "email": u["email"]} for u in users]}))


if __name__ == "__main__":
    main()
