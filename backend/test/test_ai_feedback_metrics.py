"""AI feedback loop (I-16.11): draft events per use case → `metrics_daily.ai` → admin KPI columns."""
import datetime
import uuid

import pytest

from analytics import dashboard, metrics
from analytics.events import EventSchemaError, validate_event

D0 = datetime.date(2026, 12, 6)
T0 = datetime.datetime(2026, 12, 6, 9, 0)


def ev(db, name, ts, actor=None, **props):
    db.events.insert_one({"_id": uuid.uuid4().hex, "name": name, "actor": actor, "ts": ts, "props": props})


def test_ai_events_are_in_the_schema_without_free_text():
    validate_event("ai_draft_shown", {"use_case": "custom_value_ideas"}, source="client")
    validate_event("ai_draft_accepted", {"use_case": "goal_sharpening", "edited": True}, source="client")
    validate_event("ai_draft_dismissed", {"use_case": "report_explanation"}, source="client")
    validate_event("ai_draft_rated", {"use_case": "weekly_summary", "rating": "down"}, source="client")
    for bad in ({"use_case": "chat"}, {"use_case": "goal_sharpening", "title": "my goal"}):
        with pytest.raises(EventSchemaError):
            validate_event("ai_draft_shown", bad, source="client")


def test_acceptance_and_helpful_rates_per_use_case(db):
    for _ in range(4):
        ev(db, "ai_draft_shown", T0, use_case="goal_sharpening")
    ev(db, "ai_draft_accepted", T0, "u:a", use_case="goal_sharpening", edited=False)
    ev(db, "ai_draft_accepted", T0, use_case="goal_sharpening", edited=True)
    ev(db, "ai_draft_dismissed", T0, use_case="goal_sharpening")
    ev(db, "ai_draft_shown", T0 - datetime.timedelta(days=2), use_case="custom_value_ideas")
    ev(db, "ai_draft_shown", T0, use_case="report_explanation")                 # read, never accepted
    ev(db, "ai_draft_rated", T0, use_case="report_explanation", rating="up")
    ev(db, "ai_draft_rated", T0, use_case="weekly_summary", rating="up")
    ev(db, "ai_draft_rated", T0, use_case="weekly_summary", rating="down")
    ev(db, "ai_draft_shown", T0 - datetime.timedelta(days=9), use_case="goal_sharpening")   # outside the 7 days

    metrics.aggregate(db, D0, D0, now=T0 + datetime.timedelta(hours=1))
    ai = db.metrics_daily.find_one({"_id": D0.isoformat()})["ai"]
    assert ai["shown_7d"] == 6 and ai["accepted_7d"] == 2 and ai["dismissed_7d"] == 1
    assert ai["acceptance_rate_7d"] == round(2 / 5, 4)                         # goal sharpening + custom values
    assert ai["helpful_rate_7d"] == round(2 / 3, 4)
    assert ai["by_use_case"]["goal_sharpening"]["acceptance_rate"] == 0.5
    assert ai["by_use_case"]["custom_value_ideas"]["acceptance_rate"] == 0.0
    assert ai["by_use_case"]["report_explanation"]["acceptance_rate"] is None

    row = dashboard.rows(db, D0, D0)[0]
    assert row["ai_acceptance_rate_7d"] == 0.4 and row["ai_helpful_rate_7d"] == round(2 / 3, 4)
    assert row["ai_acceptance_goal_sharpening_7d"] == 0.5 and row["ai_shown_7d"] == 6
    assert "ai_acceptance_rate_7d" in dashboard.to_csv([row]).splitlines()[0]


def test_no_ai_events_means_no_rates(db):
    metrics.aggregate(db, D0, D0, now=T0)
    ai = db.metrics_daily.find_one({"_id": D0.isoformat()})["ai"]
    assert ai["shown_7d"] == 0 and ai["acceptance_rate_7d"] is None and ai["helpful_rate_7d"] is None
