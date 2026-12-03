"""NPS / CSAT micro-surveys (I-14.13)."""
import datetime

import pytest

from analytics import metrics
from conftest import auth, insert_user

NOW = datetime.datetime.utcnow()


@pytest.fixture
def old_user(db):
    return insert_user(db, create_date=NOW - datetime.timedelta(days=45), analytics_consent=True)


def get(client, context, user="u1"):
    return client.get(f"/users/{user}/survey?context={context}", headers=auth(user)).get_json()


def post(client, user="u1", **payload):
    return client.post(f"/users/{user}/survey", json=payload, headers=auth(user))


def test_csat_after_a_weekly_review_and_nps_only_after_30_days(client, db):
    insert_user(db, create_date=NOW - datetime.timedelta(days=5))
    assert get(client, "weekly_review") == {"survey": "csat", "trigger": "weekly_review"}
    assert get(client, "app") == {"survey": None, "trigger": None}
    db.users.update_one({"_id": "u1"}, {"$set": {"create_date": NOW - datetime.timedelta(days=31)}})
    assert get(client, "app") == {"survey": "nps", "trigger": "tenure"}
    assert get(client, "nonsense")["survey"] is None


def test_shown_at_most_once_per_quarter_across_surveys(client, db, old_user):
    assert post(client, survey="nps", trigger="tenure", action="shown").status_code == 200
    assert get(client, "app")["survey"] is None and get(client, "weekly_review")["survey"] is None
    assert post(client, survey="csat", trigger="weekly_review", action="shown").status_code == 409
    db.users.update_one({"_id": "u1"}, {"$set": {"survey.last_prompted_at": NOW - datetime.timedelta(days=91)}})
    assert get(client, "app")["survey"] == "nps"


def test_an_answer_is_stored_once_as_an_event_and_counted_in_metrics(client, db, old_user):
    assert post(client, survey="nps", trigger="tenure", action="answered", score=9).status_code == 409   # not shown
    post(client, survey="nps", trigger="tenure", action="shown")
    resp = post(client, survey="nps", trigger="tenure", action="answered", score=11)
    assert resp.status_code == 400 and resp.get_json()["code"] == "VALIDATION_ERROR"
    assert post(client, survey="nps", trigger="tenure", action="answered", score=10).status_code == 200
    assert post(client, survey="nps", trigger="tenure", action="answered", score=0).status_code == 409   # once
    event = db.events.find_one({"name": "survey_answered"})
    assert event["props"] == {"survey": "nps", "trigger": "tenure", "score": 10} and event["actor"].startswith("u:")
    metrics.aggregate(db, event["ts"].date(), event["ts"].date())
    m = db.metrics_daily.find_one({})["surveys"]
    assert m["nps"] == {"responses": 1, "promoters": 1, "passives": 0, "detractors": 0, "score": 100.0}


def test_dismissing_counts_and_closes_the_survey(client, db):
    insert_user(db)
    post(client, survey="csat", trigger="weekly_review", action="shown")
    assert post(client, survey="csat", trigger="weekly_review", action="dismissed").status_code == 200
    assert db.events.count_documents({"name": "survey_dismissed"}) == 1
    assert post(client, survey="csat", trigger="weekly_review", action="answered", score=5).status_code == 409


def test_bad_requests_and_other_users(client, db, old_user, other_user):
    assert post(client, survey="nps", trigger="weekly_review", action="shown").status_code == 400
    assert post(client, survey="poll", trigger="tenure", action="shown").status_code == 400
    assert post(client, survey="nps", trigger="tenure", action="nope").status_code == 400
    assert client.get("/users/u1/survey?context=app", headers=auth("u2")).status_code == 403
