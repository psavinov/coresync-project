"""Repository for check-ins (I-02.01). At most one log per (action, occurrence date): a second check-in for the
same occurrence updates it (status / note) instead of adding a duplicate — the unique index backs this up."""
from pymongo import ReturnDocument

from db.model.action_log import ActionLog
from util.time_util import utcnow

COLLECTION = "action_logs"


def record_check_in(db, user_id, action, occurrence_date, status, note=None):
    """Upsert the log for this occurrence. Returns (log dict, created: bool)."""
    log = ActionLog(user_id=user_id, action_id=action["_id"], goal_id=action["goal_id"], value_id=action["value_id"],
                    occurrence_date=occurrence_date, status=status, note=note or None)
    now = utcnow()
    on_insert = {k: v for k, v in log.model_dump(by_alias=True).items() if k not in ("status", "note", "updated_at")}
    before = db[COLLECTION].find_one_and_update(
        {"action_id": action["_id"], "occurrence_date": occurrence_date, "user_id": user_id},
        {"$set": {"status": log.status, "note": log.note, "updated_at": now}, "$setOnInsert": on_insert},
        upsert=True, return_document=ReturnDocument.BEFORE)
    saved = db[COLLECTION].find_one({"action_id": action["_id"], "occurrence_date": occurrence_date, "user_id": user_id})
    return saved, before is None


def delete_check_in(db, user_id, action_id, occurrence_date):
    """True if a log was removed (undo)."""
    result = db[COLLECTION].delete_one({"user_id": user_id, "action_id": action_id, "occurrence_date": occurrence_date})
    return result.deleted_count == 1


def list_logs(db, user_id, date_from=None, date_to=None, action_id=None):
    """Logs in [date_from, date_to] (inclusive "YYYY-MM-DD" strings), oldest first."""
    query = {"user_id": user_id}
    if date_from or date_to:
        query["occurrence_date"] = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    if action_id:
        query["action_id"] = action_id
    return list(db[COLLECTION].find(query).sort([("occurrence_date", 1), ("action_id", 1)]))
