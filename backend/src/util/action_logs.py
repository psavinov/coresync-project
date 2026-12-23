"""Repository for check-ins (I-02.01). At most one log per (action, occurrence date): a second check-in for the
same occurrence updates it (status / note) instead of adding a duplicate — the unique index backs this up."""
from pymongo import ReturnDocument

from db.model.action_log import ActionLog
from util.time_util import utcnow

COLLECTION = "action_logs"


MUTABLE = ("status", "note", "reason", "reason_inferred", "reason_score", "updated_at")


def record_check_in(db, user_id, action, occurrence_date, status, note=None, reason=None, inferred=None):
    """Upsert the log for this occurrence. Returns (log dict, created: bool). `reason` (I-16.15): the skip chip;
    `inferred`: (theme, score) derived from the note. Both are kept only for a skip; a new check-in replaces them."""
    skipped = status == "skipped"
    theme, score = inferred if (skipped and inferred and not reason) else (None, None)
    log = ActionLog(user_id=user_id, action_id=action["_id"], goal_id=action.get("goal_id"), value_id=action["value_id"],
                    amount=action.get("progress_amount") or 1, occurrence_date=occurrence_date, status=status, note=note or None,
                    reason=reason if skipped else None, reason_inferred=theme, reason_score=score)
    now = utcnow()
    dumped = log.model_dump(by_alias=True)
    on_insert = {k: v for k, v in dumped.items() if k not in MUTABLE}
    before = db[COLLECTION].find_one_and_update(
        {"action_id": action["_id"], "occurrence_date": occurrence_date, "user_id": user_id},
        {"$set": {**{k: dumped[k] for k in MUTABLE if k != "updated_at"}, "updated_at": now},
         "$setOnInsert": on_insert},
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
