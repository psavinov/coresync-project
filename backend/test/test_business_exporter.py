"""Business exporter and plan_stats job (OB-12): counts match a hand-built plan, k-anonymity, no content read,
failed queries are omitted, scrape protection, and (with MONGO_TEST_URI) the exporter user's real access."""
import datetime as dt
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from wsgiref.util import setup_testing_defaults

import mongomock
import pytest
from prometheus_client import CollectorRegistry, generate_latest

from analytics import plan_stats
from metrics import definitions as d
from metrics_exporter import collectors, privacy, settings as exporter_settings
from metrics_exporter.collectors import BusinessCollector, kpi_values, plan_samples
from metrics_exporter.server import make_app

NOW = dt.datetime(2026, 12, 10, 12, 0)
ROOT = Path(__file__).resolve().parents[2]
MONGO_TEST_URI = os.environ.get("MONGO_TEST_URI")


def by_name(samples, name):
    return {tuple(sorted(s.labels.items())): s.value for s in samples if s.name == name}


# ---- k-anonymity --------------------------------------------------------------------------------------------------

def test_small_buckets_are_removed_zero_is_kept_and_partitions_get_complementary_suppression():
    buckets = {"en": (40, 40), "ru": (3, 3), "es": (9, 9), "xx": (0, 0)}
    assert privacy.suppress(buckets) == {"en": 40, "es": 9, "xx": 0}
    # one hidden bucket in a group with a known total: the smallest other one goes too (es 9 < en 40; xx is 0 users)
    assert privacy.suppress(buckets, [("en", "ru", "es")]) == {"en": 40, "xx": 0}
    assert privacy.suppress({"a": (2, 2), "b": (3, 3), "c": (50, 50)}, [("a", "b", "c")]) == {"c": 50}   # two hidden
    assert privacy.enough(5) and not privacy.enough(4) and not privacy.enough(None)


def test_the_floor_is_a_single_constant():
    assert privacy.K_MIN == 5
    assert collectors.enough is privacy.enough and collectors.suppress is privacy.suppress      # one place


# ---- plan_stats on a hand-built plan ----------------------------------------------------------------------------

def _goal(uid, gid, targets=(), **extra):
    doc = {"_id": gid, "user_id": uid, "value_id": f"{uid}-v", "title": f"secret title {gid}", "description": "private",
           "weight": 3, "achieved": False, "create_date": NOW - dt.timedelta(days=5), "last_modified_date": NOW,
           "min": None, "mid": None, "max": None, "archived_at": None}
    for level in targets:
        doc[level] = f"private target text {level}"
    doc.update(extra)
    return doc


def _action(uid, aid, gid, **extra):
    return {"_id": aid, "user_id": uid, "goal_id": gid, "value_id": f"{uid}-v", "summary": "private summary",
            "repeat": False, "start_date": NOW - dt.timedelta(days=40), "end_date": None, "archived_at": None, **extra}


@pytest.fixture
def plan_db():
    db = mongomock.MongoClient().db
    for i in range(1, 8):
        uid = f"u{i}"
        db.users.insert_one({"_id": uid, "email": f"{uid}@example.com", "name": "Private", "email_verified": i != 7,
                             "language": "ru" if i == 2 else "en", **({"email_status": "undeliverable"} if i == 3 else {})})
        if i == 7:
            continue                                                   # u7: no values at all
        db.values.insert_one({"_id": f"{uid}-v", "user_id": uid, "title": "private value", "weight": 4, "archived_at": None})
    u = "u1"
    db.goals.insert_many([
        _goal(u, "g0"),                                                                      # 0 targets, no actions
        _goal(u, "g1", ("min",), weight=1),                                                  # 1 target
        _goal(u, "g2", ("min", "mid"), deadline=dt.datetime(2026, 12, 1), weight=5),          # overdue
        _goal(u, "g3", ("min", "mid", "max"), deadline=dt.datetime(2026, 12, 20)),           # due soon
        _goal(u, "g4", ("min", "mid", "max"), create_date=dt.datetime(2026, 9, 1)),          # stale
        _goal(u, "g5", ("min",), achieved=True),                                             # achieved: not open
        _goal(u, "g6", (), archived_at=NOW - dt.timedelta(days=1)),                          # archived
    ])
    db.actions.insert_many([_action(u, f"a{n}", f"g{n}") for n in (1, 2, 3, 4)]
                           + [_action(u, "a9", "g6", archived_at=NOW, repeat=True, repeat_rule="daily")])
    db.action_logs.insert_many([
        {"user_id": u, "action_id": "a1", "occurrence_date": "2026-12-08", "status": "done", "note": "private"},
        {"user_id": u, "action_id": "a4", "occurrence_date": "2026-10-15", "status": "done"},     # before the window
    ])
    for i in range(2, 7):                                                    # u2…u6: one complete goal and a repeat
        uid = f"u{i}"
        db.goals.insert_one(_goal(uid, f"{uid}-g", ("min", "mid", "max")))
        db.actions.insert_one(_action(uid, f"{uid}-a", f"{uid}-g", repeat=True, repeat_rule="weekly"))
    db.sessions.insert_many([{"_id": f"s{i}", "user_id": f"u{i}", "last_used_at": NOW - dt.timedelta(days=i),
                              "expires_at": NOW + dt.timedelta(days=20)} for i in range(1, 6)])
    db.reports.insert_many([
        {"_id": f"r{i}", "user_id": f"u{i}", "created_at": NOW - dt.timedelta(days=2),
         "metrics": {"alignment": 50 + 10 * i, "follow_through": i / 10,
                     "by_value": {f"u{i}-v": {"status": "aligned" if i % 2 else "needs_attention", "importance": 1.0}}}}
        for i in range(1, 7)] + [{"_id": "old", "user_id": "u1", "created_at": NOW - dt.timedelta(days=90),
                                  "metrics": {"alignment": 1}}])
    return db


def test_target_fill_and_goal_issues_match_the_hand_built_plan(plan_db):
    doc = plan_stats.compute(plan_db, NOW)
    # open goals: u1 g0…g4 (5) + one per u2…u6 with all three targets (5)
    filled = {k: v["value"] for k, v in doc["goals_by_targets_filled"]["buckets"].items()}
    assert filled == {"0": 1, "1": 1, "2": 1, "3": 7}
    fill = {k: v["value"] for k, v in doc["goal_target_fill_ratio"]["buckets"].items()}
    assert fill == {"min": 0.9, "mid": 0.8, "max": 0.7} and doc["goal_target_fill_ratio"]["users"] == 6
    issues = {k: v["value"] for k, v in doc["goal_issues"]["buckets"].items()}
    assert issues == {"without_actions": 1, "without_targets": 1, "overdue": 1, "due_soon": 1, "stale": 1,
                      "too_many_ongoing": 0}
    assert doc["goal_issues"]["buckets"]["without_targets"]["users"] == 1
    insight = {k: v["value"] for k, v in doc["users_with_insight"]["buckets"].items()}
    assert insight["GOALS_OVERDUE"] == 1 and insight["WINS"] == 1 and insight["VALUES_WITHOUT_GOALS"] == 0
    stages = {k: v["value"] for k, v in doc["users_by_structure"]["buckets"].items()}
    assert stages == {"no_values": 1, "values_only": 0, "goals_no_actions": 0, "active_plan": 6}
    weights = {k: v["value"] for k, v in doc["goals_by_weight"]["buckets"].items()}
    assert weights == {"low": 1, "neutral": 8, "high": 1}
    repeats = {k: v["value"] for k, v in doc["actions_by_repeat"]["buckets"].items()}
    assert repeats["none"] == 4 and repeats["weekly"] == 5 and repeats["daily"] == 0       # archived a9 not counted
    assert doc["per_user_entities"]["goals"] == {"users": 6, "stats": {"avg": 1.8333, "p50": 1, "p90": 6}}


def test_archived_and_achieved_are_counted_separately(plan_db):
    entities = plan_stats.compute(plan_db, NOW)["entities"]
    assert entities["goals"] == {"open": 10, "achieved": 1, "archived": 1}
    assert entities["actions"] == {"active": 9, "archived": 1}
    assert entities["values"] == {"active": 6, "archived": 0}
    assert entities["users"] == {"total": 7, "verified": 6}
    assert entities["check_ins"] == {"all": 2} and entities["reports"] == {"all": 7}


def test_users_by_state_and_reports_read_the_latest_report_of_35_days(plan_db):
    doc = plan_stats.compute(plan_db, NOW)
    state = {k: v["value"] for k, v in doc["users_by_state"]["buckets"].items()}
    assert state == {"active_30d": 5, "dormant": 2, "unverified": 1, "email_undeliverable": 1}
    assert doc["alignment_score"] == {"users": 6, "stats": {"avg": 85.0, "p10": 60, "p50": 80, "p90": 110}}
    assert doc["value_status"]["users"] == 6
    assert doc["value_status"]["buckets"]["aligned"] == {"value": 0.5, "users": 3}


def test_the_job_never_reads_text_fields(plan_db, monkeypatch):
    """Projections leave every text field out; goal targets reach Python only as booleans."""
    seen, nested = [], []
    real_find, real_aggregate = mongomock.collection.Collection.find, mongomock.collection.Collection.aggregate

    def find(self, filter=None, projection=None, *a, **k):
        if not nested:                                  # mongomock runs aggregate() through find()
            seen.append(("find", self.name, projection))
        return real_find(self, filter, projection, *a, **k)

    def aggregate(self, pipeline, *a, **k):
        seen.append(("aggregate", self.name, pipeline))
        nested.append(1)
        try:
            return real_aggregate(self, pipeline, *a, **k)
        finally:
            nested.pop()

    monkeypatch.setattr(mongomock.collection.Collection, "find", find)
    monkeypatch.setattr(mongomock.collection.Collection, "aggregate", aggregate)
    inputs = []
    real_build = plan_stats.report_insights.build
    monkeypatch.setattr(plan_stats.report_insights, "build",
                        lambda v, g, a, lg, today: inputs.append((v, g, a, lg)) or real_build(v, g, a, lg, today))
    plan_stats.compute(plan_db, NOW)

    text = {"title", "description", "summary", "note", "notes", "category", "template", "email", "name", "body"}
    reads = {(op, coll) for op, coll, _ in seen}
    assert ("aggregate", "goals") in reads and ("find", "values") in reads and ("find", "users") in reads
    for op, coll, spec in seen:
        if coll in ("values", "goals", "actions", "action_logs", "reports", "users") and op == "find":
            assert spec, f"{coll} is read without a projection"
            assert not text & {k.split(".")[0] for k, v in spec.items() if v}, (coll, spec)
            assert not {"min", "mid", "max"} & set(spec), (coll, spec)
        if op == "aggregate" and coll == "goals":
            project = next(stage["$project"] for stage in spec if "$project" in stage)
            assert not text & {k for k, v in project.items() if v == 1}
            assert all(isinstance(project[level], dict) for level in ("min", "mid", "max"))    # booleans, not the text
    for values, goals, actions, logs in inputs:
        for item in values + goals + actions + logs:
            assert not text & set(item), item
        assert all(isinstance(g[level], bool) for g in goals for level in ("min", "mid", "max"))


def test_plan_stats_job_stores_one_document(plan_db, monkeypatch):
    from jobs import analytics as analytics_jobs
    monkeypatch.setattr(analytics_jobs, "_db", lambda: plan_db)
    analytics_jobs.aggregate_plan_stats.fn()
    analytics_jobs.aggregate_plan_stats.fn()
    assert plan_db.plan_stats.count_documents({}) == 1
    assert plan_db.plan_stats.find_one()["_id"] == "current"


# ---- exporter: what reaches Prometheus --------------------------------------------------------------------------

def test_percentiles_and_shares_are_omitted_below_five_users(plan_db):
    doc = plan_stats.compute(plan_db, NOW)
    samples = plan_samples(doc)
    assert by_name(samples, "coresync_alignment_score")[(("stat", "p50"),)] == 80
    assert (("kind", "goals"), ("stat", "p90")) in by_name(samples, "coresync_per_user_entities")
    doc["alignment_score"]["users"] = 4
    doc["per_user_entities"]["goals"]["users"] = 4
    doc["goal_target_fill_ratio"]["users"] = 4
    doc["value_status"]["users"] = 4
    samples = plan_samples(doc)
    assert not by_name(samples, "coresync_alignment_score")
    assert not by_name(samples, "coresync_goal_target_fill_ratio")
    assert not by_name(samples, "coresync_value_status")
    assert (("kind", "goals"), ("stat", "p90")) not in by_name(samples, "coresync_per_user_entities")


def test_breakdowns_under_five_users_are_absent_but_totals_are_not(plan_db):
    samples = plan_samples(plan_stats.compute(plan_db, NOW))
    language = by_name(samples, "coresync_users_by_language")
    assert (("language", "ru"),) not in language and (("language", "es"),) in language        # 1 user hidden, 0 shown
    assert (("language", "en"),) not in language        # complementary: en = total − ru otherwise
    issues = by_name(samples, "coresync_goal_issues")
    assert (("issue", "overdue"),) not in issues and issues[(("issue", "too_many_ongoing"),)] == 0
    state = by_name(samples, "coresync_users_by_state")
    assert state == {}          # dormant (2) hidden, so active_30d too (total known); unverified, undeliverable (1)
    entities = by_name(samples, "coresync_entities")
    assert entities[(("kind", "users"), ("state", "total"))] == 7                            # whole-population total


def _daily(day, **over):
    doc = {"_id": day.isoformat(), "date": dt.datetime(day.year, day.month, day.day), "complete": True, "signups": 2,
           "active": {"dau": 3, "wau": 4, "mau": 10}, "north_star": {"follow_through_users_7d": 2},
           "engagement": {"check_ins_per_wau": 1.5}, "outcome": {"follow_through_rate_7d": 0.5, "goals_achieved": 1},
           "cohort": {"size": 1, "activated_24h": 1, "retained": {"d1": 1, "d7": 0, "d30": None},
                      "funnel_7d": {"email_verified": 1, "value_created": 1, "goal_created": 0, "action_created": 0,
                                    "check_in_done": 0, "user_signed_up": 1}},
           "surveys": {"nps": {"responses": 1, "promoters": 1, "detractors": 0}, "csat": {"responses": 0, "mean": None}},
           "ai": {"acceptance_rate_7d": 0.5, "helpful_rate_7d": 1.0, "rated_up_7d": 6, "rated_down_7d": 0,
                  "by_use_case": {"goal_sharpening": {"shown": 2}, "custom_value_ideas": {"shown": 1}}}}
    doc.update(over)
    return doc


def test_kpis_copy_metrics_daily_pool_cohorts_and_apply_the_floors():
    days = [dt.date(2026, 12, 9) - dt.timedelta(days=n) for n in range(40)]
    docs = [_daily(day) for day in days]
    docs[0]["cohort"] = {"size": 1, "activated_24h": 1, "retained": {"d1": None, "d7": None, "d30": None}, "funnel_7d": None}
    values = kpi_values(docs)
    assert values["dau"] == 3 and values["wau"] == 4 and values["mau"] == 10 and values["signups"] == 2
    assert values["north_star_users_7d"] == 2 and values["goals_achieved"] == 1
    assert values["stickiness_ratio"] == 0.3                       # MAU 10 >= 5
    assert "check_ins_per_wau" not in values and "follow_through_rate_7d" not in values         # WAU 4 < 5
    assert values["activation_rate"] == 1.0 and values["retention_d1"] == 1.0 and values["retention_d7"] == 0.0
    assert "retention_d30" not in values                           # no final D30 cohort
    assert values["funnel_value_created_rate"] == 1.0 and values["funnel_goal_created_rate"] == 0.0
    assert values["nps_score"] == 100.0 and "csat_mean" not in values                       # 7 answers; 0 CSAT
    assert "ai_acceptance_rate_7d" not in values and values["ai_helpful_rate_7d"] == 1.0    # 3 shown; 6 ratings
    assert set(values) <= set(d.KPIS)


def test_pooled_cohorts_hide_small_pools():
    from analytics.metrics import pooled_cohort
    docs = [_daily(dt.date(2026, 12, 9) - dt.timedelta(days=n)) for n in range(4)]
    assert pooled_cohort(docs, ("activated_24h",)) == (1.0, 4)
    assert "activation_rate" not in kpi_values(docs)


def _collector(db, **kw):
    clock = {"t": 1000.0}
    collector = BusinessCollector(db, clock=lambda: clock["t"], now=lambda: NOW, **kw)
    return collector, clock


@pytest.fixture
def live_db():
    db = mongomock.MongoClient().db
    db.metrics_daily.insert_many([_daily(dt.date(2026, 12, 9) - dt.timedelta(days=n)) for n in range(10)]
                                 + [{"_id": "2026-12-10", "complete": False, "active": {"dau": 99}}])
    db.metrics_view_moderation.insert_many([{"status": "open", "created_at": NOW - dt.timedelta(hours=5)},
                                            {"status": "reviewing", "created_at": NOW - dt.timedelta(hours=1)},
                                            {"status": "dismissed", "created_at": NOW - dt.timedelta(days=9)}])
    db.metrics_view_support.insert_many([{"status": "open", "type": "bug", "created_at": NOW - dt.timedelta(hours=2)},
                                         {"status": "open", "type": "bug", "created_at": NOW - dt.timedelta(hours=3)},
                                         {"status": "closed", "type": "support", "created_at": NOW - dt.timedelta(days=3)}])
    db.metrics_view_outbox.insert_many([{"channel": "email", "status": "failed", "created_at": NOW - dt.timedelta(minutes=10)},
                                        {"channel": "email", "status": "sent", "created_at": NOW - dt.timedelta(days=1)},
                                        {"channel": "push", "status": "pending", "created_at": NOW - dt.timedelta(days=1)}])
    db.metrics_view_sessions.insert_many([{"expires_at": NOW + dt.timedelta(days=1)}, {"expires_at": NOW - dt.timedelta(days=1)}])
    db.metrics_view_experiments.insert_many([{"status": "running"}, {"status": "draft"}])
    db.metrics_view_flags.insert_many([{"enabled": True}, {"enabled": True}, {"enabled": False}])
    return db


def test_billing_query_is_silent_without_the_view(live_db):
    collector, _ = _collector(live_db)
    samples = collector.samples()
    assert not by_name(samples, "coresync_subscriptions") and not by_name(samples, "coresync_mrr")
    assert collector.errors["billing"] == 0


def test_billing_query_counts_subscriptions_and_mrr(live_db):
    live_db.metrics_view_billing.insert_many([
        {"plan": "plus", "state": "active", "currency": "eur", "mrr": 500}, {"plan": "plus", "state": "active", "currency": "eur", "mrr": 500},
        {"plan": "pro", "state": "trialing", "currency": "eur", "mrr": 0}, {"plan": "weird", "state": "active", "currency": "gbp", "mrr": 7}])
    collector, _ = _collector(live_db)
    samples = collector.samples()
    subs = by_name(samples, "coresync_subscriptions")
    assert subs[(("plan", "plus"), ("state", "active"))] == 2 and subs[(("plan", "other"), ("state", "active"))] == 1
    assert by_name(samples, "coresync_mrr") == {(("currency", "eur"),): 1000, (("currency", "other"),): 7}


def test_live_queries_read_the_views(live_db):
    collector, _ = _collector(live_db)
    samples = collector.samples()
    one = lambda name, **labels: by_name(samples, name).get(tuple(sorted(labels.items())))     # noqa: E731
    assert one("coresync_moderation_reports_open") == 2
    assert one("coresync_moderation_oldest_open_age_seconds") == 5 * 3600
    assert one("coresync_support_tickets_open", type="bug") == 2 and one("coresync_support_tickets_open", type="support") == 0
    assert one("coresync_support_tickets_oldest_open_age_seconds", type="bug") == 3 * 3600
    assert one("coresync_email_outbox_pending") == 1 and one("coresync_email_outbox_oldest_age_seconds") == 600
    assert one("coresync_sessions_active") == 1
    assert one("coresync_experiments_running") == 1 and one("coresync_flags_enabled") == 2
    assert one("coresync_kpi", kpi="dau") == 3                                       # the complete day, not today's 99
    assert one("coresync_kpi_as_of_timestamp_seconds") == dt.datetime(2026, 12, 9, tzinfo=dt.timezone.utc).timestamp()
    assert one("coresync_exporter_query_errors_total", query="kpi") == 0
    assert one("coresync_exporter_last_success_timestamp_seconds") == 1000.0
    assert not by_name(samples, "coresync_entities")                                  # no plan_stats document yet


def test_a_failed_query_is_counted_and_its_metrics_are_omitted_not_stale(live_db, monkeypatch):
    collector, clock = _collector(live_db)
    assert by_name(collector.samples(), "coresync_sessions_active")
    calls = {"n": 0}

    def broken(db, now):
        calls["n"] += 1
        raise TimeoutError("server selection")

    monkeypatch.setitem(collectors.QUERIES, "sessions", broken)
    collector.samples()
    assert calls["n"] == 0                                          # cached for 60 s: no new query
    clock["t"] += 60
    samples = collector.samples()
    assert calls["n"] == 1
    assert not by_name(samples, "coresync_sessions_active")         # omitted, not the previous value
    assert by_name(samples, "coresync_flags_enabled")              # the other queries still answer
    assert by_name(samples, "coresync_exporter_query_errors_total")[(("query", "sessions"),)] == 1
    assert by_name(samples, "coresync_exporter_last_success_timestamp_seconds")[()] == 1000.0     # not advanced


def test_exposition_uses_only_declared_names_and_closed_labels(live_db, plan_db):
    live_db.plan_stats.insert_one(plan_stats.compute(plan_db, NOW))
    live_db.metrics_view_support.insert_one({"status": "open", "type": "victim@example.com", "created_at": NOW})
    registry = CollectorRegistry(auto_describe=False)
    registry.register(_collector(live_db)[0])
    text = generate_latest(registry).decode()
    assert 'coresync_support_tickets_open{type="other"} 1.0' in text
    assert "victim" not in text and "example.com" not in text and "secret" not in text
    exporter_names = {m.name for m in d.EXPORTER_DEFINITIONS}
    for family in registry.collect():
        name = family.name + ("_total" if family.type == "counter" else "")
        assert name in exporter_names, name
    series = sum(1 for line in text.splitlines() if line and not line.startswith("#"))
    assert series <= 250, series


def test_exporter_metrics_stay_inside_the_business_budget():
    worst = 0
    for m in d.EXPORTER_DEFINITIONS:
        combos = 1
        for values in m.labels.values():
            combos *= len(values) + 1
        worst += combos
    assert worst <= 500, worst


def test_app_processes_never_create_exporter_metrics():
    import metrics
    registry = CollectorRegistry()
    metrics.bind(registry)
    try:
        text = generate_latest(registry).decode()
        assert "coresync_kpi" not in text and "coresync_entities" not in text
        with pytest.raises(ValueError, match="unknown metric"):
            metrics.set_gauge("kpi", 1, kpi="dau")
    finally:
        metrics.unbind()
    assert "metrics_exporter" not in Path(ROOT / "backend" / "src" / "app_factory.py").read_text(encoding="utf-8")


def test_closed_lists_follow_their_sources():
    from db.model.types import LANGUAGES, REPEAT_RULES
    from report import engine, rules
    from support.service import TYPES
    assert d.LANGUAGES == LANGUAGES == plan_stats.LANGUAGES
    assert d.TICKET_TYPES == TYPES
    assert set(d.INSIGHT_CODES) == set(rules.SEVERITY)
    assert d.REPEAT_TYPES == ("none", *REPEAT_RULES)
    assert d.VALUE_STATUSES == (engine.STATUS_NONE, engine.STATUS_ALIGNED, engine.STATUS_UNDER, engine.STATUS_OVER)
    assert d.GOAL_ISSUES == plan_stats.GOAL_ISSUES
    assert tuple(collectors.QUERIES) == d.EXPORTER_QUERIES and set(collectors.SOURCES) == set(d.EXPORTER_QUERIES)
    js = (ROOT / "mongo" / "initdb" / "30-metrics-user.js").read_text(encoding="utf-8")
    for source in collectors.SOURCES.values():
        assert source in js, f"{source} is not granted to the exporter user"


# ---- scrape protection and settings -----------------------------------------------------------------------------

def _get(app, path, auth=None):
    environ = {"PATH_INFO": path, "REQUEST_METHOD": "GET"}
    if auth:
        environ["HTTP_AUTHORIZATION"] = auth
    setup_testing_defaults(environ)
    status = {}
    body = b"".join(app(environ, lambda s, h: status.setdefault("s", s)))
    return int(status["s"].split()[0]), body


def test_metrics_need_the_bearer_token_outside_dev_mode(live_db):
    registry = CollectorRegistry(auto_describe=False)
    registry.register(_collector(live_db)[0])
    app = make_app(registry, "t" * 24)
    assert _get(app, "/metrics")[0] == 401
    assert _get(app, "/metrics", "Bearer wrong")[0] == 401
    code, body = _get(app, "/metrics", "Bearer " + "t" * 24)
    assert code == 200 and b"coresync_sessions_active" in body
    assert _get(app, "/health/live")[0] == 200 and _get(app, "/other")[0] == 404
    assert _get(make_app(registry, ""), "/metrics")[0] == 200                    # dev mode


def test_settings_refuse_unsafe_production_values(tmp_path):
    secret = tmp_path / "pw"
    secret.write_text("a-real-password-0123\n")
    good = {"METRICS_TOKEN": "x" * 16, "MONGO_METRICS_PASSWORD_FILE": str(secret)}
    loaded = exporter_settings.load(good)
    assert loaded.password == "a-real-password-0123" and loaded.port == 9192 and not loaded.dev_mode
    for bad in ({**good, "METRICS_TOKEN": "short"},
                {"METRICS_TOKEN": "x" * 16, "MONGO_METRICS_PASSWORD": exporter_settings.LOCAL_PASSWORD},
                {**good, "MONGO_METRICS_URI": "mongodb://u:p@mongo:27017/"}):
        with pytest.raises(exporter_settings.SettingsError):
            exporter_settings.load(bad)
    dev = exporter_settings.load({"DEV_MODE": "true", "MONGO_METRICS_PASSWORD": exporter_settings.LOCAL_PASSWORD})
    assert dev.dev_mode and dev.token == ""


# ---- the real MongoDB user (integration) ------------------------------------------------------------------------

@pytest.mark.skipif(not MONGO_TEST_URI or not shutil.which("mongosh"),
                    reason="set MONGO_TEST_URI (a user that may create users and roles) and install mongosh")
def test_exporter_user_reads_aggregates_and_views_only():
    import pymongo
    from pymongo.errors import OperationFailure
    suffix = uuid.uuid4().hex[:8]
    database, user, role, password = f"ob12_{suffix}", f"ob12_metrics_{suffix}", f"ob12Role{suffix}", uuid.uuid4().hex
    root = pymongo.MongoClient(MONGO_TEST_URI, serverSelectionTimeoutMS=3000)
    app = root[database]
    try:
        app.values.insert_one({"_id": "v1", "user_id": "u1", "title": "private"})
        app.events.insert_one({"name": "x"})
        app.users.insert_one({"_id": "u1", "email": "private@example.com"})
        app.abuse_reports.create_index([("status", 1), ("created_at", 1)], name="queue")
        app.abuse_reports.insert_one({"_id": "r1", "reporter": "u1", "status": "open", "reason": "private",
                                      "created_at": NOW})
        app.support_tickets.create_index([("status", 1), ("last_message_at", -1)], name="status_activity")
        app.sessions.create_index([("expires_at", 1)], expireAfterSeconds=0, name="ttl_session_expiry")
        app.metrics_daily.insert_one(_daily(dt.date(2026, 12, 9)))
        env = {**os.environ, "MONGO_METRICS_USERNAME": user, "MONGO_METRICS_ROLE": role,
               "MONGO_METRICS_PASSWORD": password, "DATABASE_NAME": database}
        for _ in range(2):                                                            # idempotent
            subprocess.run(["mongosh", MONGO_TEST_URI, "--quiet", "--file",
                            str(ROOT / "mongo" / "initdb" / "30-metrics-user.js")], env=env, check=True,
                           capture_output=True, timeout=60)
        client = pymongo.MongoClient(_host_uri(MONGO_TEST_URI), username=user, password=password,
                                     authSource="admin", serverSelectionTimeoutMS=3000)
        db = client[database]
        assert db.metrics_daily.find_one({}, {"_id": 1})
        assert list(db.metrics_view_moderation.find()) == [{"status": "open", "created_at": NOW}]   # no _id / reporter
        for forbidden in ("values", "events", "users", "abuse_reports", "reports", "action_logs"):
            with pytest.raises(OperationFailure):
                db[forbidden].find_one()
        collector = BusinessCollector(db, now=lambda: NOW)
        collector.samples()
        assert collector.errors == {name: 0 for name in collectors.QUERIES}
        for view, match in (("metrics_view_moderation", {"status": {"$in": ["open", "reviewing"]}}),
                            ("metrics_view_support", {"status": "open"}),
                            ("metrics_view_sessions", {"expires_at": {"$gt": NOW}})):
            plan = str(db.command({"explain": {"aggregate": view, "pipeline": [{"$match": match}], "cursor": {}}}))
            assert "IXSCAN" in plan and "COLLSCAN" not in plan, (view, plan[:400])
        client.close()
    finally:
        root.drop_database(database)
        if root.admin.command("usersInfo", user)["users"]:
            root.admin.command("dropUser", user)
        if root.admin.command("rolesInfo", role)["roles"]:
            root.admin.command("dropRole", role)
        root.close()


def _host_uri(uri):
    """The URI without its credentials (the exporter user signs in separately)."""
    scheme, rest = uri.split("://", 1)
    return f"{scheme}://{rest.split('@', 1)[-1]}"


def test_mongo_scripts_create_the_exporter_user_on_old_volumes():
    script = (ROOT / "scripts" / "mongo_enable_auth.sh").read_text(encoding="utf-8")
    assert "30-metrics-user.js" in script
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "metrics-exporter:" in compose and "metrics-mongo-user:" in compose
    exporter = compose.split("metrics-exporter:")[1].split("\n\n")[0]
    assert "ports:" not in exporter, "the exporter must not publish a host port"
    assert "python\", \"-m\", \"metrics_exporter" in exporter
    prometheus = (ROOT / "monitoring" / "prometheus.yml").read_text(encoding="utf-8")
    assert "metrics-exporter:9192" in prometheus
