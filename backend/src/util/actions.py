"""Hard delete of a user's actions with what hangs off them (BE-14: no orphaned reminders)."""
from util import reminder_schedule, reminder_skips


def delete_actions(db, user_id, query):
    """Delete this user's actions matching `query`, their reminder skips and schedule rows, in that order."""
    action_ids = [a["_id"] for a in db.actions.find({**query, "user_id": user_id}, {"_id": 1})]
    if action_ids:
        reminder_skips.delete_many(db, {"action_id": {"$in": action_ids}, "user_id": user_id})
        reminder_schedule.remove_actions(db, action_ids)
        db.actions.delete_many({"_id": {"$in": action_ids}})
