"""Plan structure, quality and stock counts for Prometheus (OB-12, Metrics-Catalog §2.2-B/B2) → one `plan_stats`
document, recomputed hourly by `jobs.analytics.aggregate_plan_stats`. The business exporter reads only this
document, so no scan of a user collection runs at scrape time and the exporter needs no access to them.

Content-free by construction (docs/privacy/business-metrics.md §4): values, goals and actions are read with
projections that leave out every text field. Goal targets (`min`/`mid`/`max` are free text) are turned into
booleans inside MongoDB (`$project`), so their text never reaches this process. No category, template or title is
read. Stored are counts, shares and per-user statistics, each with the number of users behind it (`users`), so
the exporter can apply the k-anonymity floor (`metrics_exporter.privacy`); suppression happens there, in one place.

Definitions are the report engine's own: goal issues and insight codes come from `report.insights.build` run on the
same inputs the report uses (today = the UTC date), weight bands from `report.rules`; alignment, value status and
follow-through are read from each user's latest report snapshot (`reports.metrics`) of the last
REPORT_WINDOW_DAYS days.

    {_id: "current", computed_at, duration_seconds, algorithm_version,
     entities {kind: {state: n}}, users_by_state, users_by_language {bucket: {value, users}},
     social_stock {state: n},
     goal_target_fill_ratio {users, buckets {level: {value}}},
     goals_by_targets_filled, goal_issues, users_with_insight, users_by_structure, goals_by_weight,
     actions_by_repeat, value_status {users?, buckets {bucket: {value, users}}},
     per_user_entities {kind: {users, stats}}, alignment_score {users, stats}, plan_follow_through_ratio {users, stats}}
"""
import datetime as dt
import time

from db.model.types import REPEAT_RULES
from report import insights as report_insights
from report import rules
from report.occurrences import SCHEDULE_FIELDS
from report.engine import STATUS_ALIGNED, STATUS_NONE, STATUS_OVER, STATUS_UNDER
from util.time_util import utcnow

COLLECTION = "plan_stats"
DOC_ID = "current"
BATCH = 500                        # users per round of plan queries (each query uses the user_id indexes)
ACTIVE_DAYS = 30                   # users_by_state active_30d: a refresh session used within this many days
CONVERSATION_ACTIVE_DAYS = 30      # social_stock conversations_active: a message within this many days
REPORT_WINDOW_DAYS = 35            # latest report per user, weekly reports plus one missed week
UNDELIVERABLE = "undeliverable"    # email_delivery.bounces.UNDELIVERABLE (not imported: needs Flask)
VALUE_STATUSES = (STATUS_NONE, STATUS_ALIGNED, STATUS_UNDER, STATUS_OVER)
LANGUAGES = ("en", "ru", "es")
ISSUE_OF_CODE = {"GOALS_NO_ACTIONS": "without_actions", "GOALS_WITHOUT_TARGETS": "without_targets",
                 "GOALS_OVERDUE": "overdue", "GOALS_DUE_SOON": "due_soon", "GOALS_STALE": "stale"}
GOAL_ISSUES = (*ISSUE_OF_CODE.values(), "too_many_ongoing")
TARGETS = report_insights.TARGET_LEVELS
ACTIVE = {"archived_at": None}

# What is read from the plan collections: never title, description, notes, category, template or target text.
VALUE_FIELDS = {"_id": 1, "user_id": 1, "weight": 1}
ACTION_FIELDS = {"_id": 1, "user_id": 1, "goal_id": 1, "value_id": 1, **SCHEDULE_FIELDS}
LOG_FIELDS = {"_id": 0, "user_id": 1, "action_id": 1, "occurrence_date": 1, "status": 1}
GOAL_PLAIN_FIELDS = ("user_id", "value_id", "weight", "achieved", "deadline", "create_date", "last_modified_date")
REPORT_FIELDS = {"_id": 0, "user_id": 1, "created_at": 1, "metrics.alignment": 1, "metrics.follow_through": 1,
                 "metrics.by_value": 1}


def _is_set(field):
    """MongoDB expression: the text field holds something (not missing, null or empty). Only the boolean leaves."""
    return {"$and": [{"$ne": [{"$ifNull": [f"${field}", None]}, None]}, {"$ne": [f"${field}", ""]}]}


def goal_pipeline(match):
    project = {"_id": 1, **{k: 1 for k in GOAL_PLAIN_FIELDS}, **{level: {"$or": [_is_set(level), _is_set(f"measure.{level}")]} for level in TARGETS}}
    return [{"$match": match}, {"$project": project}]


def weight_band(weight):
    if weight is None:
        return None
    if weight <= rules.LOW_IMPORTANCE:
        return "low"
    if weight >= rules.HIGH_IMPORTANCE:
        return "high"
    return "neutral"


def repeat_type(action):
    if not action.get("repeat"):
        return "none"
    rule = action.get("repeat_rule")
    return rule if rule in REPEAT_RULES else "other"


def percentile(sorted_values, q):
    """Nearest-rank percentile of an ascending list (q in 0–100)."""
    if not sorted_values:
        return None
    rank = max(1, -(-q * len(sorted_values) // 100))        # ceil(q/100 · n)
    return sorted_values[int(rank) - 1]


def stats(values, wanted):
    values = sorted(v for v in values if v is not None)
    out = {}
    for name in wanted:
        if name == "avg":
            out[name] = round(sum(values) / len(values), 4) if values else None
        else:
            p = percentile(values, int(name[1:]))
            out[name] = round(p, 4) if p is not None else None
    return {"users": len(values), "stats": out}


class _Buckets:
    """Counts per bucket with the distinct users behind each (for the k-anonymity floor)."""

    def __init__(self, names):
        self.names = tuple(names)
        self.value = {n: 0 for n in self.names}
        self.users = {n: set() for n in self.names}

    def add(self, name, user_id, n=1):
        if name not in self.value:            # an unknown value is kept apart; the exporter maps it to "other"
            self.value[name], self.users[name] = 0, set()
        self.value[name] += n
        self.users[name].add(user_id)

    def doc(self):
        return {"buckets": {n: {"value": self.value[n], "users": len(self.users[n])} for n in self.value}}


def _by_user(docs):
    out = {}
    for doc in docs:
        out.setdefault(doc["user_id"], []).append(doc)
    return out


def _load_plans(db, user_ids, today):
    query = {"user_id": {"$in": user_ids}, **ACTIVE}
    values = _by_user(db.values.find(query, VALUE_FIELDS))
    goals = _by_user(db.goals.aggregate(goal_pipeline(query)))
    actions = _by_user(db.actions.find(query, ACTION_FIELDS))
    since = (today - dt.timedelta(days=rules.STALE_AFTER_DAYS + 1)).isoformat()
    logs = _by_user(db.action_logs.find({"user_id": {"$in": user_ids}, "occurrence_date": {"$gte": since}},
                                        LOG_FIELDS))
    return values, goals, actions, logs


def _latest_reports(db, now):
    latest = {}
    for doc in db.reports.find({"created_at": {"$gte": now - dt.timedelta(days=REPORT_WINDOW_DAYS)}}, REPORT_FIELDS):
        seen = latest.get(doc["user_id"])
        if seen is None or doc["created_at"] > seen["created_at"]:
            latest[doc["user_id"]] = doc
    return latest


def _count(db, name, query):
    return db[name].count_documents(query)


def _user_states(db, users, now):
    active_users = set(db.sessions.distinct("user_id", {"last_used_at": {"$gte": now - dt.timedelta(days=ACTIVE_DAYS)}}))
    by_state = _Buckets(("active_30d", "dormant", "unverified", "email_undeliverable"))
    by_language = _Buckets(LANGUAGES)
    for user in users:
        uid = user["_id"]
        by_state.add("active_30d" if uid in active_users else "dormant", uid)
        if not user.get("email_verified"):
            by_state.add("unverified", uid)
        if user.get("email_status") == UNDELIVERABLE:
            by_state.add("email_undeliverable", uid)
        by_language.add(user.get("language") or "en", uid)
    return {"users_by_state": by_state.doc(), "users_by_language": by_language.doc()}


class _Plans:
    """Accumulates the plan-structure families over users, one user at a time."""

    def __init__(self):
        self.fill = {level: 0 for level in TARGETS}
        self.filled, self.issues = _Buckets(("0", "1", "2", "3")), _Buckets(GOAL_ISSUES)
        self.insights = _Buckets(rules.SEVERITY)
        self.stages = _Buckets(("no_values", "values_only", "goals_no_actions", "active_plan"))
        self.weights, self.repeats = _Buckets(("low", "neutral", "high")), _Buckets(("none", *REPEAT_RULES))
        self.per_user = {"values": [], "goals": [], "actions": []}
        self.open_goals, self.open_goal_users = 0, set()

    def add(self, uid, values, goals, actions, logs, today):
        for kind, items in (("values", values), ("goals", goals), ("actions", actions)):
            if items:
                self.per_user[kind].append(len(items))
        self.stages.add("no_values" if not values else "active_plan" if actions
                        else "values_only" if not goals else "goals_no_actions", uid)
        for action in actions:
            self.repeats.add(repeat_type(action), uid)
        if values:
            self._insights(uid, values, goals, actions, logs, today)

    def _insights(self, uid, values, goals, actions, logs, today):
        result = report_insights.build(values, goals, actions, logs, today)
        for insight in result["problems"] + result["wins"]:
            self.insights.add(insight["code"], uid)
            issue = ISSUE_OF_CODE.get(insight["code"])
            if issue:
                self.issues.add(issue, uid, len(insight["entity_ids"]))
        value_ids = {x["_id"] for x in values}
        open_goals = [x for x in goals if not x.get("achieved") and x.get("value_id") in value_ids]
        crowded = next((set(i["entity_ids"]) for i in result["problems"] if i["code"] == "FOCUS"
                        and "too_many_ongoing_goals" in i["params"].get("reasons", [])), set())
        ongoing = sum(1 for x in open_goals if x.get("value_id") in crowded and not x.get("deadline"))
        if ongoing:
            self.issues.add("too_many_ongoing", uid, ongoing)
        for goal in open_goals:
            self.open_goals += 1
            self.open_goal_users.add(uid)
            levels = [level for level in TARGETS if goal.get(level)]
            for level in levels:
                self.fill[level] += 1
            self.filled.add(str(len(levels)), uid)
            band = weight_band(goal.get("weight"))
            if band:
                self.weights.add(band, uid)

    def doc(self):
        total = self.open_goals
        return {
            "goal_target_fill_ratio": {"users": len(self.open_goal_users), "buckets": {
                level: {"value": round(self.fill[level] / total, 4) if total else 0} for level in TARGETS}},
            "goals_by_targets_filled": self.filled.doc(),
            "goal_issues": self.issues.doc(),
            "users_with_insight": self.insights.doc(),
            "users_by_structure": self.stages.doc(),
            "goals_by_weight": self.weights.doc(),
            "actions_by_repeat": self.repeats.doc(),
            "per_user_entities": {kind: stats(counts, ("avg", "p50", "p90")) for kind, counts in self.per_user.items()},
        }


def _plan_structure(db, user_ids, today):
    plans = _Plans()
    for start in range(0, len(user_ids), BATCH):
        batch = user_ids[start:start + BATCH]
        values, goals, actions, logs = _load_plans(db, batch, today)
        for uid in batch:
            plans.add(uid, values.get(uid, []), goals.get(uid, []), actions.get(uid, []), logs.get(uid, []), today)
    return plans.doc()


def _report_stats(db, now):
    statuses, alignment, follow, report_users = _Buckets(VALUE_STATUSES), [], [], set()
    for uid, report in _latest_reports(db, now).items():
        metrics = report.get("metrics") or {}
        report_users.add(uid)
        alignment.append(metrics.get("alignment"))
        follow.append(metrics.get("follow_through"))
        for row in (metrics.get("by_value") or {}).values():
            if isinstance(row, dict) and row.get("status"):
                statuses.add(row["status"], uid)
    pairs = sum(statuses.value.values())
    value_status = statuses.doc()
    for bucket in value_status["buckets"].values():
        bucket["value"] = round(bucket["value"] / pairs, 4) if pairs else 0
    value_status["users"] = len(report_users)
    return {"alignment_score": stats(alignment, ("avg", "p10", "p50", "p90")), "value_status": value_status,
            "plan_follow_through_ratio": stats(follow, ("avg", "p50"))}


def _entities(db, users):
    archived = {"archived_at": {"$ne": None}}
    goals_achieved = _count(db, "goals", {**ACTIVE, "achieved": True})
    return {
        "values": {"active": _count(db, "values", ACTIVE), "archived": _count(db, "values", archived)},
        "goals": {"open": _count(db, "goals", ACTIVE) - goals_achieved, "achieved": goals_achieved,
                  "archived": _count(db, "goals", archived)},
        "actions": {"active": _count(db, "actions", ACTIVE), "archived": _count(db, "actions", archived)},
        "check_ins": {"all": db.action_logs.estimated_document_count()},
        "users": {"total": len(users), "verified": sum(1 for u in users if u.get("email_verified"))},
        "reports": {"all": db.reports.estimated_document_count()},
    }


def _social_stock(db, now):
    return {
        "invites_pending": _count(db, "invites", {"status": "pending", "expires_at": {"$gt": now}}),
        "connections": _count(db, "contacts", {"active": True}),
        "conversations_active": _count(db, "conversations", {
            "last_message_at": {"$gte": now - dt.timedelta(days=CONVERSATION_ACTIVE_DAYS)}}),
    }


def compute(db, now=None):
    """The plan_stats document for `now` (not stored; see `aggregate`)."""
    started = time.monotonic()
    now = now or utcnow()
    users = list(db.users.find({}, {"_id": 1, "email_verified": 1, "email_status": 1, "language": 1}))
    return {
        "_id": DOC_ID,
        "computed_at": now,
        "algorithm_version": rules.ALGORITHM_VERSION,
        "entities": _entities(db, users),
        **_user_states(db, users, now),
        "social_stock": _social_stock(db, now),
        **_plan_structure(db, [u["_id"] for u in users], now.date()),
        **_report_stats(db, now),
        "duration_seconds": round(time.monotonic() - started, 3),
    }


def aggregate(db, now=None):
    """Recompute and store the plan_stats document; returns it."""
    doc = compute(db, now)
    db[COLLECTION].replace_one({"_id": DOC_ID}, doc, upsert=True)
    return doc
