"""The exporter's queries and the Prometheus collector that serves their results (OB-12).

Each query is a function `(db, now) -> [Sample]`. `BusinessCollector` runs all of them at most once per cache
period (60 s), each on its own with a 5 s client-side timeout. A query that fails is counted in
`coresync_exporter_query_errors_total{query}` and its metrics are left out of that scrape: a stale value is never
served (the daily KPIs and the hourly plan statistics carry their own `…_as_of_timestamp_seconds`).

Where each query reads (the exporter's MongoDB user can read nothing else, mongo/initdb/30-metrics-user.js):

| query | source | what is read |
|-------|--------|--------------|
| kpi | `metrics_daily` | the newest complete days (aggregates only) |
| plan_stats | `plan_stats` | the one document the hourly job writes (aggregates only) |
| moderation | view `metrics_view_moderation` on `abuse_reports` | status, created_at |
| support | view `metrics_view_support` on `support_tickets` | status, type, created_at |
| outbox | view `metrics_view_outbox` on `deliveries` | channel, status, created_at |
| sessions | view `metrics_view_sessions` on `sessions` | expires_at |
| experiments | view `metrics_view_experiments` on `experiments` | status |
| flags | view `metrics_view_flags` on `flags` | enabled |
| billing | view `metrics_view_billing` (created by plan 10; absent today) | plan, state, currency, mrr |

The views project away `_id` and every identifier or text field, so the user can't read ids, e-mails, messages,
tokens or allowlists even by mistake. Live queries filter on indexed fields (status, expires_at); experiments and
flags are a handful of configuration documents.
"""
import calendar
import datetime as dt
import logging
import threading
import time
from collections import namedtuple

from metrics.definitions import BY_NAME, COUNTER, EXPORTER_QUERIES
from metrics_exporter.privacy import enough, suppress

log = logging.getLogger("metrics_exporter")

QUERY_TIMEOUT_SECONDS = 5
CACHE_SECONDS = 60
KPI_DOCS = 45                 # newest complete days read: 7 pooled cohorts whose D30 is final need ~38
OTHER = "other"

SOURCES = {
    "kpi": "metrics_daily",
    "plan_stats": "plan_stats",
    "moderation": "metrics_view_moderation",
    "support": "metrics_view_support",
    "outbox": "metrics_view_outbox",
    "sessions": "metrics_view_sessions",
    "experiments": "metrics_view_experiments",
    "flags": "metrics_view_flags",
    "billing": "metrics_view_billing",
}
MODERATION_OPEN = ("open", "reviewing")                      # social.models.REPORT_STATUSES still to handle
OUTBOX_PENDING = ("pending", "sending", "failed")            # util.deliveries: not sent yet, still retried
AI_ACCEPTABLE = ("goal_sharpening", "custom_value_ideas")    # analytics.metrics.AI_ACCEPTABLE

Sample = namedtuple("Sample", "name labels value")


def _ts(value):
    """Unix seconds of a naive-UTC datetime (how pymongo returns dates)."""
    return calendar.timegm(value.utctimetuple()) + value.microsecond / 1e6


def _age(now, oldest):
    return max((now - oldest).total_seconds(), 0.0) if oldest else 0.0


def _get(doc, *path):
    for key in path:
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc


# --- daily KPIs ------------------------------------------------------------------------------------------------------
KPI_PROJECTION = {"_id": 1, "date": 1, "signups": 1, "active": 1, "north_star": 1, "engagement.check_ins_per_wau": 1,
                  "outcome": 1, "cohort": 1, "surveys": 1, "ai.acceptance_rate_7d": 1, "ai.helpful_rate_7d": 1,
                  "ai.rated_up_7d": 1, "ai.rated_down_7d": 1, "ai.by_use_case": 1}


def kpi_values(docs):
    """{kpi: value} for the last complete day from metrics_daily documents (newest first), floors applied."""
    from analytics import metrics as definitions        # the one definition of every KPI (OB-10 §1)
    if not docs:
        return {}
    latest = docs[0]
    active = latest.get("active") or {}
    wau, mau = active.get("wau") or 0, active.get("mau") or 0
    out = {
        "north_star_users_7d": _get(latest, "north_star", "follow_through_users_7d"),
        "dau": active.get("dau"), "wau": active.get("wau"), "mau": active.get("mau"),
        "goals_achieved": _get(latest, "outcome", "goals_achieved"),
        "signups": latest.get("signups"),
    }
    if enough(mau):
        out["stickiness_ratio"] = definitions.stickiness(latest)
    if enough(wau):
        out["check_ins_per_wau"] = _get(latest, "engagement", "check_ins_per_wau")
        out["follow_through_rate_7d"] = _get(latest, "outcome", "follow_through_rate_7d")
    # activation counts sign-up + 24 h: final once day 1 is over, like D1 retention
    activated = [d for d in docs if _get(d, "cohort", "retained", "d1") is not None]
    pooled = {"activation_rate": definitions.pooled_cohort(activated, ("activated_24h",))}
    for n in definitions.RETENTION_DAYS:
        pooled[f"retention_d{n}"] = definitions.pooled_cohort(docs, ("retained", f"d{n}"))
    for step in definitions.FUNNEL[1:]:
        pooled[f"funnel_{step}_rate"] = definitions.pooled_cohort(docs, ("funnel_7d", step))
    for name, (rate, size) in pooled.items():
        if enough(size):
            out[name] = rate
    surveys = definitions.surveys_7d(docs)
    if enough(surveys["nps_responses"]):
        out["nps_score"] = surveys["nps_score"]
    if enough(surveys["csat_responses"]):
        out["csat_mean"] = surveys["csat_mean"]
    ai = latest.get("ai") or {}
    if enough(sum(_get(ai, "by_use_case", uc, "shown") or 0 for uc in AI_ACCEPTABLE)):
        out["ai_acceptance_rate_7d"] = ai.get("acceptance_rate_7d")
    if enough((ai.get("rated_up_7d") or 0) + (ai.get("rated_down_7d") or 0)):
        out["ai_helpful_rate_7d"] = ai.get("helpful_rate_7d")
    return {k: v for k, v in out.items() if v is not None}


def kpi(db, now):
    docs = list(db[SOURCES["kpi"]].find({"complete": True}, KPI_PROJECTION).sort("_id", -1).limit(KPI_DOCS))
    if not docs:
        return []
    samples = [Sample("coresync_kpi", {"kpi": name}, value) for name, value in kpi_values(docs).items()]
    if isinstance(docs[0].get("date"), dt.datetime):
        samples.append(Sample("coresync_kpi_as_of_timestamp_seconds", {}, _ts(docs[0]["date"])))
    return samples


# --- hourly plan statistics ------------------------------------------------------------------------------------------
# family -> (metric, label, kind): kind "breakdown" (k floor per bucket; partition = the buckets add up to a known
# total), "ratio" (k floor on the family's users), "stats" (k floor per kind / on the family's users)
PLAN_FAMILIES = {
    "users_by_state": ("coresync_users_by_state", "state", "breakdown", [("active_30d", "dormant")]),
    "users_by_language": ("coresync_users_by_language", "language", "breakdown", "all"),
    "goals_by_targets_filled": ("coresync_goals_by_targets_filled", "filled", "breakdown", "all"),
    "goal_issues": ("coresync_goal_issues", "issue", "breakdown", []),
    "users_with_insight": ("coresync_users_with_insight", "code", "breakdown", []),
    "users_by_structure": ("coresync_users_by_structure", "stage", "breakdown", "all"),
    "goals_by_weight": ("coresync_goals_by_weight", "band", "breakdown", "all"),
    "actions_by_repeat": ("coresync_actions_by_repeat", "type", "breakdown", "all"),
    "value_status": ("coresync_value_status", "status", "breakdown", "all"),
    "goal_target_fill_ratio": ("coresync_goal_target_fill_ratio", "level", "ratio", None),
    "alignment_score": ("coresync_alignment_score", "stat", "stats", None),
    "plan_follow_through_ratio": ("coresync_plan_follow_through_ratio", "stat", "stats", None),
}


def plan_samples(doc):
    samples = []
    for kind, states in (doc.get("entities") or {}).items():
        for state, value in (states or {}).items():
            samples.append(Sample("coresync_entities", {"kind": kind, "state": state}, value))
    for state, value in (doc.get("social_stock") or {}).items():
        samples.append(Sample("coresync_social_stock", {"state": state}, value))
    for family, (metric, label, kind, partitions) in PLAN_FAMILIES.items():
        data = doc.get(family) or {}
        if kind == "breakdown":
            buckets = {name: (b.get("value", 0), b.get("users", 0)) for name, b in (data.get("buckets") or {}).items()}
            if "users" in data and not enough(data["users"]):          # shares over too few users (value_status)
                continue
            groups = [tuple(buckets)] if partitions == "all" else partitions
            for name, value in suppress(buckets, groups).items():
                samples.append(Sample(metric, {label: name}, value))
        elif kind == "ratio":
            if enough(data.get("users")):
                samples += [Sample(metric, {label: name}, b.get("value")) for name, b in (data.get("buckets") or {}).items()]
        elif enough(data.get("users")):
            samples += [Sample(metric, {label: name}, v) for name, v in (data.get("stats") or {}).items()]
    for plan_kind, data in (doc.get("per_user_entities") or {}).items():
        if enough((data or {}).get("users")):
            samples += [Sample("coresync_per_user_entities", {"kind": plan_kind, "stat": name}, v)
                        for name, v in (data.get("stats") or {}).items()]
    if doc.get("computed_at") is not None:
        samples.append(Sample("coresync_plan_stats_as_of_timestamp_seconds", {}, _ts(doc["computed_at"])))
    return [s for s in samples if s.value is not None]


def plan_stats(db, now):
    doc = db[SOURCES["plan_stats"]].find_one({"_id": "current"})
    return plan_samples(doc) if doc else []


# --- live operational stocks -----------------------------------------------------------------------------------------
def _open_and_oldest(collection, query):
    rows = list(collection.aggregate([{"$match": query},
                                      {"$group": {"_id": None, "n": {"$sum": 1}, "oldest": {"$min": "$created_at"}}}]))
    return (rows[0]["n"], rows[0]["oldest"]) if rows else (0, None)


def moderation(db, now):
    n, oldest = _open_and_oldest(db[SOURCES["moderation"]], {"status": {"$in": list(MODERATION_OPEN)}})
    return [Sample("coresync_moderation_reports_open", {}, n),
            Sample("coresync_moderation_oldest_open_age_seconds", {}, _age(now, oldest))]


def support(db, now):
    from metrics.definitions import TICKET_TYPES
    rows = {t: (0, None) for t in TICKET_TYPES}
    for row in db[SOURCES["support"]].aggregate([
            {"$match": {"status": "open"}},
            {"$group": {"_id": "$type", "n": {"$sum": 1}, "oldest": {"$min": "$created_at"}}}]):
        key = row["_id"] if row["_id"] in rows else OTHER
        n, oldest = rows.get(key, (0, None))
        dates = [d for d in (oldest, row["oldest"]) if d is not None]
        rows[key] = (n + row["n"], min(dates) if dates else None)
    samples = []
    for ticket_type, (n, oldest) in rows.items():
        samples.append(Sample("coresync_support_tickets_open", {"type": ticket_type}, n))
        samples.append(Sample("coresync_support_tickets_oldest_open_age_seconds", {"type": ticket_type}, _age(now, oldest)))
    return samples


def outbox(db, now):
    n, oldest = _open_and_oldest(db[SOURCES["outbox"]], {"status": {"$in": list(OUTBOX_PENDING)}, "channel": "email"})
    return [Sample("coresync_email_outbox_pending", {}, n),
            Sample("coresync_email_outbox_oldest_age_seconds", {}, _age(now, oldest))]


def sessions(db, now):
    return [Sample("coresync_sessions_active", {}, db[SOURCES["sessions"]].count_documents({"expires_at": {"$gt": now}}))]


def experiments(db, now):
    return [Sample("coresync_experiments_running", {}, db[SOURCES["experiments"]].count_documents({"status": "running"}))]


def flags(db, now):
    return [Sample("coresync_flags_enabled", {}, db[SOURCES["flags"]].count_documents({"enabled": True}))]


def billing(db, now):
    """Subscriptions and MRR from the view plan 10 will create; nothing (not an error) while it doesn't exist.

    A missing view is an empty collection to pymongo, so the stub needs no existence check and no extra privilege.
    """
    from metrics.definitions import BILLING_PLANS, CURRENCIES, SUBSCRIPTION_STATES
    samples = []
    for row in db[SOURCES["billing"]].aggregate([{"$group": {"_id": {"plan": "$plan", "state": "$state"},
                                                              "n": {"$sum": 1}}}]):
        plan, state = row["_id"].get("plan"), row["_id"].get("state")
        samples.append(Sample("coresync_subscriptions", {"plan": plan if plan in BILLING_PLANS else OTHER,
                                                         "state": state if state in SUBSCRIPTION_STATES else OTHER}, row["n"]))
    if samples:
        for row in db[SOURCES["billing"]].aggregate([{"$match": {"state": "active"}},
                                                     {"$group": {"_id": "$currency", "mrr": {"$sum": "$mrr"}}}]):
            samples.append(Sample("coresync_mrr", {"currency": row["_id"] if row["_id"] in CURRENCIES else OTHER},
                                  row["mrr"] or 0))
    return samples


QUERIES = {"kpi": kpi, "plan_stats": plan_stats, "moderation": moderation, "support": support, "outbox": outbox,
           "sessions": sessions, "experiments": experiments, "flags": flags, "billing": billing}
assert tuple(QUERIES) == EXPORTER_QUERIES


def _timeout(seconds):
    import pymongo
    return pymongo.timeout(seconds)


class BusinessCollector:
    """prometheus_client custom collector: runs the queries when the cache is older than `cache_seconds`."""

    def __init__(self, db, cache_seconds=CACHE_SECONDS, timeout=QUERY_TIMEOUT_SECONDS, clock=time.time, now=None):
        from util.time_util import utcnow
        self.db, self.cache_seconds, self.timeout, self.clock = db, cache_seconds, timeout, clock
        self.now = now or utcnow
        self.errors = {name: 0 for name in QUERIES}
        self.results = {}
        self.refreshed_at = None
        self.duration = None
        self.last_success = None
        self._lock = threading.Lock()

    def refresh(self):
        started = time.monotonic()
        now, results, failed = self.now(), {}, False
        for name, query in QUERIES.items():
            try:
                with _timeout(self.timeout):
                    results[name] = query(self.db, now)
            except Exception as exc:            # one broken query must not take the others down
                failed = True
                self.errors[name] += 1
                log.warning("metrics_exporter: query %s failed: %s", name, type(exc).__name__)
        self.results = results                  # a failed query has no entry: its metrics are omitted, not stale
        self.duration = time.monotonic() - started
        self.refreshed_at = self.clock()
        if not failed:
            self.last_success = self.refreshed_at

    def samples(self):
        with self._lock:
            if self.refreshed_at is None or self.clock() - self.refreshed_at >= self.cache_seconds:
                self.refresh()
            out = [s for name in QUERIES for s in self.results.get(name, [])]
            out += [Sample("coresync_exporter_query_errors_total", {"query": q}, n) for q, n in self.errors.items()]
            if self.duration is not None:
                out.append(Sample("coresync_exporter_scrape_duration_seconds", {}, round(self.duration, 6)))
            if self.last_success is not None:
                out.append(Sample("coresync_exporter_last_success_timestamp_seconds", {}, self.last_success))
            return out

    def describe(self):
        return []                               # don't run the queries when the collector is registered

    def collect(self):
        from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily
        series = {}                             # name -> {label values: value}; unknown label values add up in "other"
        for sample in self.samples():
            definition = BY_NAME[sample.name]
            values = tuple(str(sample.labels.get(label, "")) for label in definition.labels)
            values = tuple(v if v in definition.labels[label] else OTHER for v, label in zip(values, definition.labels))
            rows = series.setdefault(sample.name, {})
            rows[values] = rows.get(values, 0.0) + float(sample.value)
        families = []
        for name, rows in series.items():
            definition = BY_NAME[name]
            cls = CounterMetricFamily if definition.kind == COUNTER else GaugeMetricFamily
            family = cls(name, definition.help, labels=list(definition.labels))
            for values, value in rows.items():
                family.add_metric(list(values), value)
            families.append(family)
        return families
