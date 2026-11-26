"""Links from user items to suggestion templates (I-03.05): `values.template_key`, `goals/actions.template_id`."""
from util.http import error

COLLECTION = {"value": "value_templates", "goal": "goal_templates", "action": "action_templates"}


def template_problem(db, kind, key):
    """None when `key` is empty or names an active template of `kind`, else a 400 error response."""
    if not key:
        return None
    if db[COLLECTION[kind]].find_one({"_id": key, "active": True}, {"_id": 1}) is None:
        return error(400, f"Unknown or inactive {kind} template '{key}'.", code="UNKNOWN_TEMPLATE", params={"kind": kind})
    return None
