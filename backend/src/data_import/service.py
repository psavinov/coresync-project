"""Import goals and habits (I-15.14): plan (preview) and commit, from the normalised rows of parser.py.

`plan()` validates each row and works out what it would create, matching what the user already has by title
(case-insensitive): an existing value or goal is reused, an action whose summary already exists under that goal
is skipped. Invalid rows are reported with `{field, code}` errors and never block the valid ones. `commit()` runs the
same plan again on the server's current data (the preview isn't trusted) and inserts what's new.

Row statuses: `new` (creates something), `existing` (everything already there), `invalid`.
Error codes: REQUIRED, TOO_LONG, INVALID_TEXT, BAD_WEIGHT, BAD_DATE, BAD_REPEAT, BAD_LEVEL, ACTION_WITHOUT_GOAL,
GOAL_WITHOUT_VALUE, VALUES_LIMIT (more new values than the plan's `values.max` allows).
"""
import datetime as dt

from pydantic import TypeAdapter, ValidationError

from db.model.action import Action
from db.model.goal import Goal
from db.model.types import REPEAT_RULE_ALIASES, REPEAT_RULES, LongText, Title
from db.model.value import Value
from util.archive import ACTIVE
from util.time_util import utcnow

PALETTE = ("#4c7bd9", "#2f9e6e", "#d9822b", "#b24a8f", "#7b6fd0", "#c0504d", "#2a9fb5", "#8a8f2b")
DEFAULT_WEIGHT = 3
LEVELS = ("min", "mid", "max")
_TITLE = TypeAdapter(Title)
_LONG = TypeAdapter(LongText)
REPEAT_WORDS = {"once": "", "one-off": "", "none": "", "never": "", "": "",
                "day": "daily", "every day": "daily", "week": "weekly", "every week": "weekly",
                "month": "monthly", "every month": "monthly", "year": "yearly",
                "ежедневно": "daily", "еженедельно": "weekly", "ежемесячно": "monthly",
                "diario": "daily", "diaria": "daily", "semanal": "weekly", "mensual": "monthly", "anual": "yearly"}


def _fold(text):
    return " ".join(str(text or "").split()).casefold()


def _title(row, field, errors, required=False):
    raw = row[field]
    if not raw:
        if required:
            errors.append({"field": field, "code": "REQUIRED"})
        return None
    if len(raw) > 200:
        errors.append({"field": field, "code": "TOO_LONG"})
        return None
    try:
        return _TITLE.validate_python(raw)
    except ValidationError:
        errors.append({"field": field, "code": "INVALID_TEXT"})
        return None


def _long(row, field, errors):
    raw = row[field]
    if not raw:
        return None
    if len(raw) > 2000:
        errors.append({"field": field, "code": "TOO_LONG"})
        return None
    try:
        return _LONG.validate_python(raw)
    except ValidationError:
        errors.append({"field": field, "code": "INVALID_TEXT"})
        return None


def _weight(row, field, errors):
    raw = row[field]
    if not raw:
        return DEFAULT_WEIGHT
    try:
        number = float(raw)
        if number.is_integer() and 1 <= number <= 5:
            return int(number)
    except ValueError:
        pass
    errors.append({"field": field, "code": "BAD_WEIGHT"})
    return DEFAULT_WEIGHT


def _deadline(row, errors):
    raw = row["deadline"]
    if not raw:
        return None
    try:
        day = dt.date.fromisoformat(raw[:10])
        return dt.datetime(day.year, day.month, day.day)
    except ValueError:
        errors.append({"field": "deadline", "code": "BAD_DATE"})
        return None


def _repeat(row, errors):
    raw = _fold(row["repeat"])
    rule = REPEAT_RULE_ALIASES.get(raw, REPEAT_WORDS.get(raw, raw))
    if rule and rule not in REPEAT_RULES:
        errors.append({"field": "repeat", "code": "BAD_REPEAT"})
        return None
    return rule or None


def _level(row, errors):
    raw = _fold(row["level"]) or "min"
    raw = {"minimum": "min", "target": "mid", "stretch": "max"}.get(raw, raw)
    if raw not in LEVELS:
        errors.append({"field": "level", "code": "BAD_LEVEL"})
        return "min"
    return raw


def _value_limit(db, user_id):
    from rbac.service import entitlements
    try:
        return entitlements(user_id, db=db).limit("values.max")
    except Exception:
        return None


def plan(db, user_id, rows):
    """{"rows": [...], "summary": {...}, "_create": internal} — what an import of `rows` would do now."""
    values = {_fold(v["title"]): v["_id"] for v in db.values.find({"user_id": user_id, **ACTIVE}, {"title": 1})}
    goals = {(g["value_id"], _fold(g["title"])): g["_id"]
             for g in db.goals.find({"user_id": user_id, **ACTIVE}, {"title": 1, "value_id": 1})}
    actions = {(a["goal_id"], _fold(a.get("summary"))) for a in db.actions.find({"user_id": user_id, **ACTIVE},
                                                                                 {"summary": 1, "goal_id": 1})}
    limit = _value_limit(db, user_id)
    room = None if limit is None else max(0, limit - len(values))

    new_values, new_goals, new_actions = {}, {}, {}     # folded key → spec (first row wins)
    out = []
    for row in rows:
        errors = []
        value = _title(row, "value", errors, required=True)
        goal = _title(row, "goal", errors)
        action = _long(row, "action", errors)
        if action and not goal and not row["goal"]:
            errors.append({"field": "goal", "code": "ACTION_WITHOUT_GOAL"})
        value_weight = _weight(row, "value_weight", errors)
        goal_weight = _weight(row, "goal_weight", errors)
        levels = {lvl: _long(row, lvl, errors) for lvl in LEVELS}
        deadline = _deadline(row, errors)
        repeat = _repeat(row, errors) if action else None
        level = _level(row, errors) if action else "min"

        creates = []
        if not errors:
            vkey = _fold(value)
            if vkey not in values and vkey not in new_values:
                if room is not None and len(new_values) >= room:
                    errors.append({"field": "value", "code": "VALUES_LIMIT"})
                else:
                    new_values[vkey] = {"title": value, "weight": value_weight}
                    creates.append("value")
        if not errors and goal:
            vref = values.get(_fold(value)) or ("new", _fold(value))
            gkey = (vref, _fold(goal))
            if gkey not in goals and gkey not in new_goals:
                new_goals[gkey] = {"title": goal, "weight": goal_weight, "deadline": deadline, **levels}
                creates.append("goal")
            if action:
                gref = goals.get(gkey) or ("new", gkey)
                akey = (gref, _fold(action))
                if akey not in actions and akey not in new_actions:
                    new_actions[akey] = {"summary": action, "repeat": repeat, "level": level}
                    creates.append("action")
        status = "invalid" if errors else ("new" if creates else "existing")
        out.append({"row": row["row"], "value": row["value"], "goal": row["goal"], "action": row["action"],
                    "repeat": repeat, "status": status, "creates": creates, "errors": errors})

    summary = {"rows": len(out), "values": len(new_values), "goals": len(new_goals), "actions": len(new_actions),
               "existing": sum(r["status"] == "existing" for r in out),
               "invalid": sum(r["status"] == "invalid" for r in out)}
    return {"rows": out, "summary": summary,
            "_create": {"values": new_values, "goals": new_goals, "actions": new_actions, "known_values": values,
                        "known_goals": goals}}


def commit(db, user_id, rows, today, next_position):
    """Insert what `plan()` finds new. Returns the plan (without internals) plus the created ids."""
    result = plan(db, user_id, rows)
    todo = result.pop("_create")
    now = utcnow()
    value_ids = dict(todo["known_values"])
    goal_ids = dict(todo["known_goals"])
    created = {"values": [], "goals": [], "actions": []}
    position = next_position(user_id)
    used = db.values.count_documents({"user_id": user_id})
    for i, (vkey, spec) in enumerate(todo["values"].items()):
        value = Value(user_id=user_id, title=spec["title"], weight=spec["weight"], custom=True,
                      color=PALETTE[(used + i) % len(PALETTE)], position=position + i, create_date=now,
                      last_modified_date=now)
        doc = value.to_bson()
        doc["_id"] = value.id
        db.values.insert_one(doc)
        value_ids[vkey] = value.id
        created["values"].append(value.id)
    for (vref, gfold), spec in todo["goals"].items():
        value_id = value_ids[vref[1]] if isinstance(vref, tuple) else vref
        goal = Goal(user_id=user_id, value_id=value_id, title=spec["title"], weight=spec["weight"],
                    min=spec["min"], mid=spec["mid"], max=spec["max"], deadline=spec["deadline"], create_date=now,
                    last_modified_date=now)
        doc = goal.to_bson()
        doc["_id"] = goal.id
        db.goals.insert_one(doc)
        goal_ids[(vref, gfold)] = goal.id
        created["goals"].append(goal.id)
    start = dt.datetime(today.year, today.month, today.day)
    for (gref, _), spec in todo["actions"].items():
        goal_id = goal_ids[gref[1]] if isinstance(gref, tuple) and gref[0] == "new" else gref
        goal_doc = db.goals.find_one({"_id": goal_id}, {"value_id": 1})
        action = Action(user_id=user_id, goal_id=goal_id, value_id=goal_doc["value_id"], summary=spec["summary"],
                        type=spec["level"], repeat=bool(spec["repeat"]), repeat_rule=spec["repeat"],
                        start_date=start if spec["repeat"] else None, create_date=now, last_modified_date=now)
        doc = action.to_bson()
        doc["_id"] = action.id
        db.actions.insert_one(doc)
        created["actions"].append(action.id)
    result["created"] = created
    return result


def preview(db, user_id, rows):
    result = plan(db, user_id, rows)
    result.pop("_create")
    return result
