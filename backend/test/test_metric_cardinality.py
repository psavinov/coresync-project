"""Metric guardrails (OB-02): every metric is declared once, labels come from closed lists, the docs match the code.

`make metrics-check` runs this file and the catalog check. A new metric with a `user_id` label fails here.
"""
import re
from pathlib import Path

import pytest

import metrics
from metrics import definitions as d

SRC = Path(__file__).resolve().parent.parent / "src"
FRONTEND = SRC.parents[1] / "frontend" / "coresync" / "src"
UNITLESS_HISTOGRAMS = {"coresync_web_vitals_cls"}     # OB-22: layout shift is a score, not a duration


def test_names_follow_the_conventions():
    names = [m.name for m in d.DEFINITIONS]
    assert len(names) == len(set(names))
    for m in d.DEFINITIONS:
        assert m.name.startswith("coresync_"), m.name
        assert m.task, f"{m.name} needs the OB task that owns it"
        if m.kind == d.COUNTER:
            assert m.name.endswith("_total"), m.name
        if m.kind == d.HISTOGRAM and m.name not in UNITLESS_HISTOGRAMS:
            assert m.name.endswith("_seconds"), f"{m.name}: histograms are durations in base units"


def test_no_forbidden_label_names():
    for m in d.DEFINITIONS:
        for label in m.labels:
            assert label not in d.FORBIDDEN_LABELS and not re.match(r"user|email|ip$|path|token", label), \
                f"{m.name} has the label {label!r}: user data and unbounded values are never labels"


def test_every_label_has_a_closed_list_of_values():
    for m in d.DEFINITIONS:
        for label, values in m.labels.items():
            assert isinstance(values, tuple) and values, f"{m.name}{{{label}}} needs a tuple of allowed values"
            assert len(values) == len(set(values)), f"{m.name}{{{label}}} lists a value twice"
            assert len(values) <= 80, f"{m.name}{{{label}}}: {len(values)} values is not a bounded label"


def test_histogram_buckets_and_gauge_modes():
    for m in d.DEFINITIONS:
        if m.kind == d.HISTOGRAM:
            assert 1 <= len(m.buckets) <= d.MAX_BUCKETS, m.name
            assert list(m.buckets) == sorted(m.buckets), m.name
        if m.kind == d.GAUGE:
            assert m.mode in ("livesum", "max", "min", "all", "liveall", "livemax", "livemin", "sum"), \
                f"{m.name}: a gauge declares its multiprocess_mode"


def test_worst_case_series_stay_inside_the_budget():
    series = 0
    for m in d.DEFINITIONS:
        combos = 1
        for values in m.labels.values():
            combos *= len(values) + 1                           # + "other"
        series += combos * (len(m.buckets) + 3 if m.kind == d.HISTOGRAM else 1)
    # not every combination happens (outcome × category, …); this is the ceiling the closed lists allow
    assert series < 60_000, series


def test_bound_metrics_are_all_created(monkeypatch):
    from prometheus_client import CollectorRegistry
    registry = CollectorRegistry()
    metrics.bind(registry)
    try:
        for m in d.DEFINITIONS:
            assert (m.name in metrics._state["objects"]) == (m.scope == "app"), m.name     # OB-12: exporter scope
    finally:
        metrics.unbind()


def test_unknown_label_values_become_other():
    from prometheus_client import CollectorRegistry
    registry = CollectorRegistry()
    metrics.bind(registry)
    try:
        metrics.count("email_total", category="victim@example.com", outcome="sent")
        metrics.count("email_total", category="digest", outcome="sent")
        value = lambda **labels: registry.get_sample_value("coresync_email_total", labels)   # noqa: E731
        assert value(category="other", outcome="sent") == 1 and value(category="digest", outcome="sent") == 1
        assert value(category="victim@example.com", outcome="sent") is None
    finally:
        metrics.unbind()


def test_misuse_raises_under_test_and_noop_when_unbound():
    metrics.unbind()
    metrics.count("email_total", category="digest", outcome="sent")        # unbound and METRICS_ENABLED off: no-op
    from prometheus_client import CollectorRegistry
    metrics.bind(CollectorRegistry())
    try:
        with pytest.raises(ValueError, match="unknown metric"):
            metrics.count("no_such_metric")
        with pytest.raises(ValueError, match="labels"):
            metrics.count("email_total", category="digest", user_id="u1")        # an undeclared label
        with pytest.raises(ValueError, match="labels"):
            metrics.count("email_total", category="digest")                      # a missing label
    finally:
        metrics.unbind()


def test_misuse_is_only_logged_outside_tests(monkeypatch, caplog):
    from prometheus_client import CollectorRegistry
    monkeypatch.delenv("METRICS_STRICT")
    metrics.bind(CollectorRegistry())
    try:
        metrics.count("no_such_metric_for_log")
    finally:
        metrics.unbind()
    assert "unknown metric" in caplog.text


def test_catalog_doc_matches_the_definitions():
    """docs/observability/metrics.md lists exactly the declared metrics (regenerate with `make metrics-docs`)."""
    from scripts import metrics_catalog
    text = metrics_catalog.DOC.read_text(encoding="utf-8")
    assert metrics_catalog.current(text) == metrics_catalog.render()
    documented = set(re.findall(r"`(coresync_[a-z0-9_]+)`", metrics_catalog.current(text)))
    assert documented == {m.name for m in d.DEFINITIONS} | set(metrics_catalog.EXTERNAL_ROWS)


# ---- the closed lists follow the registries they mirror ------------------------------------------------------------

def test_periodic_jobs_are_all_listed():
    from jobs.scheduler import PERIODIC_JOBS
    assert {actor.actor_name for actor, _ in PERIODIC_JOBS} == set(d.PERIODIC_JOBS)


def test_queues_are_all_listed():
    found = set()
    for path in (SRC / "jobs").glob("*.py"):
        found |= set(re.findall(r"queue=\"([a-z_]+)\"", path.read_text(encoding="utf-8")))
    found |= set(re.findall(r"queue=\"([a-z_]+)\"", (SRC / "email_delivery" / "outbox.py").read_text(encoding="utf-8")))
    assert found == set(d.QUEUES), found ^ set(d.QUEUES)


def test_rate_limiter_names_are_all_listed():
    found = set()
    for path in SRC.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        found |= set(re.findall(r"@rate_limit\([^\n]*?\"([a-z_]+)\"\)", text))
        found |= set(re.findall(r"FailureThrottle\(\"([a-z_]+)\"", text))
        found |= set(re.findall(r"too_many_requests\([^\n]*?\"([a-z_]+)\"\)", text))
    assert found, "the source scan found no limiters"
    assert found <= set(d.LIMITERS), sorted(found - set(d.LIMITERS))


def test_security_events_are_all_listed():
    found = set()
    for path in SRC.rglob("*.py"):
        found |= set(re.findall(r"security_event\(\s*\"([a-z_]+)\"", path.read_text(encoding="utf-8")))
    assert found <= set(d.SECURITY_EVENTS), sorted(found - set(d.SECURITY_EVENTS))


def test_notification_kinds_equal_the_model():
    from notifications.model import TYPES
    assert set(TYPES) == set(d.NOTIFICATION_KINDS)


def test_sse_frames_are_listed():
    from notifications.service import CONTROL_EVENTS
    assert set(CONTROL_EVENTS) | {"notification.created", "unread.count", "stream.closed"} == set(d.SSE_EVENTS)


def test_ai_lists_follow_the_code():
    from ai import adapter, rules, schemas  # noqa: F401
    assert set(adapter.names()) <= set(d.AI_PROVIDERS)
    assert set(schemas.USE_CASES) == set(d.AI_USE_CASES)


def test_error_sources_and_email_categories_are_listed():
    from email_delivery.unsubscribe import UNSUBSCRIBABLE
    from util.error_tracking import SOURCES
    assert set(SOURCES) == set(d.FRONTEND_SOURCES)
    assert set(UNSUBSCRIBABLE) <= set(d.EMAIL_CATEGORIES)
    found = set()
    for path in SRC.rglob("*.py"):
        found |= set(re.findall(r"category=\"([a-z_]+)\"", path.read_text(encoding="utf-8")))
    assert found <= set(d.EMAIL_CATEGORIES), sorted(found - set(d.EMAIL_CATEGORIES))


def test_collections_in_indexes_are_listed():
    from db import indexes
    text = Path(indexes.__file__).read_text(encoding="utf-8")
    named = set(re.findall(r"^\s*\(\"([a-z_]+)\"", text, re.M))
    assert named <= set(d.COLLECTIONS), sorted(named - set(d.COLLECTIONS))


# ---- Prometheus guards ---------------------------------------------------------------------------------------------

def test_prometheus_jobs_have_sample_and_label_limits():
    import yaml
    config = yaml.safe_load((SRC.parent.parent / "monitoring" / "prometheus.yml").read_text(encoding="utf-8"))
    for job in config["scrape_configs"]:
        assert job.get("sample_limit"), f"{job['job_name']}: set sample_limit (a noisy target must not flood the TSDB)"
        assert job.get("label_limit"), f"{job['job_name']}: set label_limit"


def test_web_vitals_route_groups_equal_the_spa_list():
    text = (FRONTEND / "util" / "webVitals.js").read_text(encoding="utf-8")
    block = re.search(r"ROUTE_GROUPS = \[(.*?)\]", text, re.S).group(1)
    assert tuple(re.findall(r"'([a-z_]+)'", block)) == d.WEB_VITALS_ROUTE_GROUPS
