"""Cross-collection consistency checks (BR-03).

MongoDB gives us no foreign keys or multi-document transactions on these paths, so references can drift: a crash
between two writes, a bug in a cascade, a restore of one collection. `run_checks(db)` reports every broken
reference it knows about, as counts plus up to five ids per check (ids only: no names, emails or content):

* rows in a user-owned collection whose user no longer exists (the account-deletion lists are the source of truth);
* goals whose value, or parent goal, is gone; actions whose goal or value is gone; check-ins whose action is gone;
* emails stored with capitals or spaces, or the same email twice ignoring case.

An account without a profile is fine: profiles are created on first read (`ensure_profile`).

Archived items still count as existing: archiving keeps their children. Run it with
`python -m scripts.consistency_check` (exit 1 when anything is found); the worker runs it nightly
(`jobs.maintenance.check_consistency`) and records a finding as an error group, which emails ops the first time.
"""
from util.account_deletion import OWNED_BY_ID, OWNED_BY_USER_ID

SAMPLE = 5


def _ids(db, collection, field="_id", query=None):
    return set(db[collection].distinct(field, query or {}))


def _missing(db, collection, field, existing, query=None):
    """`_id`s of rows in `collection` whose `field` isn't in `existing` (rows without the field are skipped)."""
    q = {field: {"$nin": list(existing), "$exists": True, "$ne": None}}
    q.update(query or {})
    return [doc["_id"] for doc in db[collection].find(q, {"_id": 1})]


def run_checks(db):
    """{check: {"count": n, "sample": [ids]}} for every check that found something; {} when all is well."""
    users = _ids(db, "users")
    found = {}

    def report(name, ids):
        if ids:
            found[name] = {"count": len(ids), "sample": sorted(str(i) for i in ids)[:SAMPLE]}

    for collection in OWNED_BY_USER_ID:
        report(f"{collection}.user_id", _missing(db, collection, "user_id", users))
    for collection in OWNED_BY_ID:
        report(f"{collection}._id", _missing(db, collection, "_id", users))

    values, goals, actions = _ids(db, "values"), _ids(db, "goals"), _ids(db, "actions")
    report("goals.value_id", _missing(db, "goals", "value_id", values))
    report("goals.parent_goal_id", _missing(db, "goals", "parent_goal_id", goals))
    report("actions.goal_id", _missing(db, "actions", "goal_id", goals))
    report("actions.value_id", _missing(db, "actions", "value_id", values))
    report("action_logs.action_id", _missing(db, "action_logs", "action_id", actions))

    emails = {}
    unnormalised = []
    for doc in db.users.find({}, {"email": 1}):
        email = doc.get("email")
        if not isinstance(email, str):
            continue
        if email != email.strip().lower():
            unnormalised.append(doc["_id"])
        emails.setdefault(email.strip().lower(), []).append(doc["_id"])
    report("users.email_normalised", unnormalised)
    report("users.email_unique", [i for ids in emails.values() if len(ids) > 1 for i in ids])
    return found


def summary(found):
    return ", ".join(f"{name}: {info['count']}" for name, info in sorted(found.items())) or "no problems"
