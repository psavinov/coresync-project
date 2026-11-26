"""Archive instead of delete (I-04.05, plans/04 §4.4).

Archiving sets `archived_at` on a value or goal and on everything under it (goals below it and their actions),
all tagged with the same `archive_group` (the id of the item the user archived). Restoring clears exactly that
group, so a goal archived on its own earlier stays archived when its value comes back. Archived items are left
out of lists, the report and notifications; `purge_archived()` hard-deletes them 30 days later.
"""
from datetime import timedelta
from util import reminder_skips

from flask import request

from util.time_util import utcnow

PURGE_AFTER = timedelta(days=30)

# Mongo matches a missing field and an explicit null alike.
ACTIVE = {"archived_at": None}


def include_archived():
    """`?archived=true` on a list endpoint includes archived items."""
    return request.args.get("archived", "").lower() in ("1", "true", "yes")


def list_query(user_id):
    query = {"user_id": user_id}
    if not include_archived():
        query.update(ACTIVE)
    return query


def descendant_goal_ids(db, user_id, goal_ids, extra=None):
    """All goals below `goal_ids` (not including them), following parent_goal_id."""
    found, frontier = set(), list(goal_ids)
    while frontier:
        query = {"parent_goal_id": {"$in": frontier}, "user_id": user_id, **(extra or {})}
        children = [g["_id"] for g in db.goals.find(query, {"_id": 1}) if g["_id"] not in found]
        found.update(children)
        frontier = children
    return found


def _mark(db, user_id, value_ids, goal_ids, group, archived_at):
    stamp = {"$set": {"archived_at": archived_at, "archive_group": group}}
    if value_ids:
        db.values.update_many({"_id": {"$in": list(value_ids)}, "user_id": user_id, **ACTIVE}, stamp)
    if goal_ids:
        db.goals.update_many({"_id": {"$in": list(goal_ids)}, "user_id": user_id, **ACTIVE}, stamp)
    action_filter = [{"goal_id": {"$in": list(goal_ids)}}] if goal_ids else []
    if value_ids:
        action_filter.append({"value_id": {"$in": list(value_ids)}})
    if action_filter:
        db.actions.update_many({"$or": action_filter, "user_id": user_id, **ACTIVE}, stamp)


def archive_value(db, user_id, value_id):
    now = utcnow()
    goal_ids = {g["_id"] for g in db.goals.find({"value_id": value_id, "user_id": user_id, **ACTIVE}, {"_id": 1})}
    _mark(db, user_id, {value_id}, goal_ids, value_id, now)
    return now


def archive_goal(db, user_id, goal_id):
    now = utcnow()
    goal_ids = {goal_id} | descendant_goal_ids(db, user_id, [goal_id], ACTIVE)
    _mark(db, user_id, set(), goal_ids, goal_id, now)
    return now


def restore_group(db, user_id, group):
    """Un-archive everything archived together with `group`."""
    unset = {"$unset": {"archived_at": "", "archive_group": ""}}
    for collection in (db.values, db.goals, db.actions):
        collection.update_many({"user_id": user_id, "archive_group": group}, unset)


def purge_archived(db, now=None):
    """Hard-delete items archived more than 30 days ago (and their actions' notifications). Idempotent."""
    cutoff = (now or utcnow()) - PURGE_AFTER
    old = {"archived_at": {"$lt": cutoff}}
    action_ids = [a["_id"] for a in db.actions.find(old, {"_id": 1})]
    if action_ids:
        reminder_skips.delete_many(db, {"action_id": {"$in": action_ids}})
        db.reminder_schedule.delete_many({"_id": {"$in": action_ids}})   # normally gone already (I-08.11)
    counts = {
        "actions": db.actions.delete_many(old).deleted_count,
        "goals": db.goals.delete_many(old).deleted_count,
        "values": db.values.delete_many(old).deleted_count,
    }
    return counts
