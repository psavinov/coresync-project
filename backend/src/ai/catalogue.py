"""Catalogue material for the context (I-16.02): suggestion-library texts, never user data.

`for_goal_sharpening(db, user_id, value_id, lang)` → `{"goals": [{id, title, min, mid, max}],
"actions": {goal_template_id: [{summary, target_level}]}}` for the value the draft goal belongs to (the same
matching as plan 3's goal suggestions, I-03.09/I-03.10).
"""
from suggestions import personal, repository
from util.archive import ACTIVE

GOALS = 10
ACTIONS_PER_GOAL = 3


def for_goal_sharpening(db, user_id, value_id, lang):
    value = db.values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE}) if value_id else None
    if not value:
        return {"goals": [], "actions": {}}
    goals = personal.goal_suggestions(db, user_id, value, lang, GOALS)["items"]
    ids = {g["id"] for g in goals}
    _, action_templates = repository.active_templates(db, "action_templates")
    actions = {}
    for doc in action_templates:
        for gid in doc.get("goal_template_ids") or []:
            if gid in ids and len(actions.setdefault(gid, [])) < ACTIONS_PER_GOAL:
                item = personal.localize_action(doc, lang)
                actions[gid].append({"summary": item["summary"], "target_level": item["target_level"] or "min"})
    return {"goals": [{k: g[k] for k in ("id", "title", "min", "mid", "max")} for g in goals],
            "actions": {gid: actions[gid] for gid in sorted(actions)}}
