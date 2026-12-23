"""Durations from templates (I-02.26, 2026-12-23): the score counts minutes, so actions taken from the suggestion library
before I-04.28 get the length their template says (others keep "not set", which counts as 30 minutes). Actions whose
length is known from their old end time are left alone. Idempotent."""
from util.date_util import action_minutes


def up(db):
    for template in db.action_templates.find({"duration_minutes": {"$gt": 0}}, {"duration_minutes": 1}):
        unset = [a["_id"] for a in db.actions.find({"template_id": template["_id"], "duration_minutes": None},
                                                   {"start_date": 1, "end_date": 1, "repeat": 1})
                 if action_minutes(a) is None]
        if unset:
            db.actions.update_many({"_id": {"$in": unset}},
                                   {"$set": {"duration_minutes": template["duration_minutes"]}, "$inc": {"version": 1}})


def down(db):
    """Nothing to undo: a duration is harmless to older code."""
