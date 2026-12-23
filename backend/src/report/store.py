"""Report snapshots (I-02.17, plans/02 §2.7): stored with compact inputs and the algorithm version, so any past
report can be shown, compared and reproduced after the user edits their data.

    {_id, user_id, created_at, trigger, algorithm_version, period {from, to}, rules,
     inputs {values, goals, actions, logs}, metrics, insights}

`inputs` keep only what the engine reads (targets as has_min/has_mid/has_max). Check-ins are packed per action as
one character per day of the look-back window (`d` done, `s` skipped, `.` none), which keeps a typical snapshot
well under 20 KB.
"""
import datetime as dt

from bson import ObjectId

from report import engine, rules
from report.retention import VISIBLE, apply_user
from report import insights as report_insights
from report.occurrences import SCHEDULE_FIELDS
from util.action_logs import list_logs
from util.archive import ACTIVE
from util.goal_measure import level_set
from util.time_util import utcnow

COLLECTION = "reports"
TRIGGERS = ("manual", "weekly", "review")
LIST_LIMIT, MAX_LIST_LIMIT = 10, 50
TARGETS = ("min", "mid", "max")
STATUS_CHAR = {"done": "d", "skipped": "s"}
CHAR_STATUS = {v: k for k, v in STATUS_CHAR.items()}
NO_LOG = "."
VALUE_FIELDS = {"title": 1, "weight": 1}
GOAL_FIELDS = {"title": 1, "value_id": 1, "parent_goal_id": 1, "weight": 1, "achieved": 1, "deadline": 1, "min": 1, "mid": 1,
               "max": 1, "measure": 1, "create_date": 1, "last_modified_date": 1}
# summary: the live report names actions (RP-03); snapshots leave it out (the insight that names one keeps its title)
ACTION_FIELDS = {"summary": 1, "goal_id": 1, "value_id": 1, **SCHEDULE_FIELDS}

LEFT_OUT = {"summary"}
SPARSE = {"duration_minutes", "pauses", "weekdays"}                # stored only when set: keeps snapshots small


def lookback_days():
    return max(rules.DONE_WINDOW_DAYS, rules.FOLLOW_THROUGH_WINDOW_DAYS, rules.STALE_AFTER_DAYS + 1)


def load_inputs(db, user_id, today, days=None):
    """Active values, goals and actions plus the check-ins the engine looks at, for `today` (user's local date).
    `days` loads a longer check-in history (the live report's rhythm, RP-03); snapshots keep `lookback_days()`."""
    values = list(db.values.find({"user_id": user_id, **ACTIVE}, VALUE_FIELDS))
    goals = list(db.goals.find({"user_id": user_id, **ACTIVE}, GOAL_FIELDS))
    actions = list(db.actions.find({"user_id": user_id, **ACTIVE}, ACTION_FIELDS))
    start = (today - dt.timedelta(days=max(days or 0, lookback_days()))).isoformat()
    logs = list_logs(db, user_id, start, today.isoformat())
    return values, goals, actions, logs


def pack_logs(logs, start, today):
    width = (today - start).days + 1
    rows = {}
    for log in logs:
        offset = (dt.date.fromisoformat(log["occurrence_date"]) - start).days
        if 0 <= offset < width and log["status"] in STATUS_CHAR:
            row = rows.setdefault(log["action_id"], [NO_LOG] * width)
            row[offset] = STATUS_CHAR[log["status"]]
    return {"from": start.isoformat(), "days": {aid: "".join(row) for aid, row in rows.items()}}


def unpack_logs(packed):
    start = dt.date.fromisoformat(packed["from"])
    return [{"action_id": aid, "occurrence_date": (start + dt.timedelta(days=i)).isoformat(), "status": CHAR_STATUS[c]}
            for aid, row in sorted(packed["days"].items()) for i, c in enumerate(row) if c != NO_LOG]


def compact(values, goals, actions, logs, today):
    goal_docs = []
    for goal in goals:
        doc = {k: goal.get(k) for k in GOAL_FIELDS if k not in TARGETS and k != "measure"}
        doc["_id"] = goal["_id"]
        doc.update({f"has_{level}": level_set(goal, level) for level in TARGETS})
        goal_docs.append(doc)
    return {
        "values": [{"_id": v["_id"], **{k: v.get(k) for k in VALUE_FIELDS}} for v in values],
        "goals": goal_docs,
        "actions": [{"_id": a["_id"], **{k: a.get(k) for k in ACTION_FIELDS if k not in LEFT_OUT and (a.get(k) or k not in SPARSE)}}
                    for a in actions],
        "logs": pack_logs(logs, today - dt.timedelta(days=lookback_days()), today),
    }


def expand(inputs):
    """Stored inputs → engine inputs (targets back as truthy placeholders)."""
    goals = []
    for goal in inputs["goals"]:
        doc = {k: v for k, v in goal.items() if not k.startswith("has_")}
        doc.update({level: "✓" if goal.get(f"has_{level}") else None for level in TARGETS})
        goals.append(doc)
    return inputs["values"], goals, inputs["actions"], unpack_logs(inputs["logs"])


def _metrics(values, goals, actions, logs, today):
    metrics = engine.compute(values, goals, actions, logs, today)
    metrics.pop("algorithm_version")
    inputs = metrics.pop("inputs")
    metrics["follow_through_counts"] = inputs["follow_through"]
    return metrics


def create_snapshot(db, user_id, today, trigger="manual", now=None, extra=None):
    if trigger not in TRIGGERS:
        raise ValueError(f"unknown trigger {trigger!r}")
    values, goals, actions, logs = load_inputs(db, user_id, today)
    doc = {
        "_id": str(ObjectId()), "user_id": user_id, "created_at": now or utcnow(), "trigger": trigger,
        "algorithm_version": rules.ALGORITHM_VERSION,
        "period": {"from": (today - dt.timedelta(days=rules.FOLLOW_THROUGH_WINDOW_DAYS - 1)).isoformat(),
                   "to": today.isoformat()},
        "rules": rules.as_dict(),
        "inputs": compact(values, goals, actions, logs, today),
        "metrics": _metrics(values, goals, actions, logs, today),
        "insights": report_insights.build(values, goals, actions, logs, today),
        **(extra or {}),
    }
    db[COLLECTION].insert_one(doc)
    apply_user(db, user_id, doc["created_at"])  # I-02.20: over the plan's limit → older ones hidden (not deleted)
    if trigger == "weekly":                    # I-08.18: the user didn't ask for it, so tell them it's ready
        from notifications import producers
        producers.report_ready(user_id, doc, db=db)
    from webhooks import service as webhooks   # I-15.13: every stored snapshot
    webhooks.emit(db, user_id, "report.ready",
                  {"report_id": doc["_id"], "trigger": trigger, "alignment": doc["metrics"].get("alignment"),
                   "follow_through": doc["metrics"].get("follow_through"), "period": doc["period"]},
                  natural_key=doc["_id"])
    return doc


def reproduce(snapshot):
    """Re-run the engine on a snapshot's stored inputs (same algorithm version) → metrics."""
    today = dt.date.fromisoformat(snapshot["period"]["to"])
    return _metrics(*expand(snapshot["inputs"]), today)


def summary(doc):
    """List entry: headline metrics, per-value shares (history chart toggle) and the counts its markers
    ("goal achieved", "value added") compare between snapshots (I-02.18)."""
    m = doc["metrics"]
    inputs = doc.get("inputs") or {}
    return {"id": doc["_id"], "created_at": doc["created_at"], "trigger": doc["trigger"],
            "algorithm_version": doc["algorithm_version"], "period": doc["period"],
            "alignment": m.get("alignment"), "follow_through": m.get("follow_through"),
            "insights": len(doc["insights"]["problems"]),
            "by_value": {vid: {"importance": v.get("importance"), "effort": v.get("effort")}
                         for vid, v in (m.get("by_value") or {}).items()},
            "values": [v["_id"] for v in inputs.get("values", [])],
            "goals_achieved": [g["_id"] for g in inputs.get("goals", []) if g.get("achieved")]}


# values and goals stay for the markers; actions and logs are the bulky part
LIST_PROJECTION = {"inputs.actions": 0, "inputs.logs": 0}


def list_snapshots(db, user_id, limit=LIST_LIMIT, before=None):
    query = {"user_id": user_id, **VISIBLE}
    if before is not None:
        query["created_at"] = {"$lt": before}
    limit = max(1, min(int(limit), MAX_LIST_LIMIT))
    return [summary(d) for d in db[COLLECTION].find(query, LIST_PROJECTION).sort("created_at", -1).limit(limit)]


DETAIL_PROJECTION = {"inputs.actions": 0, "inputs.logs": 0, "hidden_at": 0}


def _neighbour(db, user_id, created_at, newer):
    query = {"user_id": user_id, **VISIBLE, "created_at": {"$gt" if newer else "$lt": created_at}}
    doc = db[COLLECTION].find_one(query, {"created_at": 1, "trigger": 1, "metrics.alignment": 1, "algorithm_version": 1},
                                  sort=[("created_at", 1 if newer else -1)])
    if doc is None:
        return None
    return {"id": doc["_id"], "created_at": doc["created_at"], "trigger": doc["trigger"],
            "alignment": (doc.get("metrics") or {}).get("alignment"), "algorithm_version": doc.get("algorithm_version")}


def get_snapshot(db, user_id, report_id):
    """One saved report for its page (RP-01): metrics and insights as stored, the names it knew (values and goals,
    so an old report can still name a goal that was renamed or deleted since) and the previous / next visible
    snapshot for paging. Actions and check-ins stay out."""
    doc = db[COLLECTION].find_one({"_id": report_id, "user_id": user_id, **VISIBLE}, DETAIL_PROJECTION)
    if doc is None:
        return None
    inputs = doc.pop("inputs", None) or {}
    doc["values"] = [{"_id": v["_id"], "title": v.get("title"), "weight": v.get("weight")}
                     for v in inputs.get("values", [])]
    doc["goals"] = [{"_id": g["_id"], "title": g.get("title"), "value_id": g.get("value_id"),
                     "achieved": bool(g.get("achieved"))} for g in inputs.get("goals", [])]
    metrics = doc.get("metrics") or {}
    metrics["by_value"] = engine.with_points(metrics.get("by_value"))   # RP-02: older snapshots have no points yet
    doc["previous"] = _neighbour(db, user_id, doc["created_at"], newer=False)
    doc["next"] = _neighbour(db, user_id, doc["created_at"], newer=True)
    return doc


def recap_context(db, user_id, report_id):
    """RP-05: (snapshot, previous, history, focus_from) for a recap, all visible snapshots; None when the report
    is hidden, deleted or someone else's. `history` is light (headline metrics), oldest first, up to the snapshot."""
    doc = db[COLLECTION].find_one({"_id": report_id, "user_id": user_id, **VISIBLE})
    if doc is None:
        return None
    earlier = {"user_id": user_id, **VISIBLE, "created_at": {"$lt": doc["created_at"]}}
    previous = db[COLLECTION].find_one(earlier, sort=[("created_at", -1)])
    focus_from = db[COLLECTION].find_one({**earlier, "trigger": "review"}, {"review": 1, "period": 1},
                                         sort=[("created_at", -1)])
    history = list(db[COLLECTION].find({"user_id": user_id, **VISIBLE, "created_at": {"$lte": doc["created_at"]}},
                                       {"metrics.alignment": 1, "metrics.follow_through": 1, "algorithm_version": 1})
                   .sort("created_at", 1))
    history = [{"alignment": (h.get("metrics") or {}).get("alignment"),
                "follow_through": (h.get("metrics") or {}).get("follow_through"),
                "algorithm_version": h.get("algorithm_version")} for h in history]
    return doc, previous, history, focus_from


def latest_focus(db, user_id, since):
    """RP-05: the focus goal ids of the latest visible review snapshot created after `since`: (created_at, ids)."""
    doc = db[COLLECTION].find_one({"user_id": user_id, **VISIBLE, "trigger": "review", "created_at": {"$gte": since}},
                                  {"review": 1, "created_at": 1}, sort=[("created_at", -1)])
    if doc is None:
        return None, []
    return doc["created_at"], (doc.get("review") or {}).get("focus_goal_ids") or []
