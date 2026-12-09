"""`events` collection and `track()` (plans/11 I-14.02)."""
import datetime
import json

import pytest
from dramatiq import Worker

from analytics import track
from analytics import tracking
from analytics.events import EventSchemaError
from conftest import APP
from db.indexes import ANALYTICS_INDEXES
from jobs import runtime as broker_module
from util.time_util import utcnow

USER_ID = "5f2b9c1e-7a1d-4c3b-9e8f-1234567890ab"
GOAL = {"goal_id": "g-1", "value_id": "v-1", "has_deadline": True, "from_template": False, "is_sub_goal": False}


@pytest.fixture(autouse=True)
def clear_salt_cache():
    tracking._salt_cache.clear()
    yield
    tracking._salt_cache.clear()


@pytest.fixture
def consenting(db):
    for uid in (USER_ID, "someone-else"):
        db.users.insert_one({"_id": uid, "email": f"{uid}@example.com", "analytics_consent": True})


@pytest.mark.usefixtures("consenting")
def test_track_stores_pseudonymous_event(app, db):
    with app.test_request_context():
        event_id = track("goal_created", GOAL, user_id=USER_ID, locale="ru", theme="dark")
    doc = db.events.find_one({"_id": event_id})
    assert doc["name"] == "goal_created" and doc["props"] == GOAL
    assert doc["locale"] == "ru" and doc["theme"] == "dark" and doc["app_version"] == "dev"
    assert doc["actor"].startswith("u:") and doc["salt_id"]
    # Acceptance: no raw user id anywhere in the stored document
    assert USER_ID not in json.dumps(doc, default=str)


@pytest.mark.usefixtures("consenting")
def test_same_user_same_actor_within_a_period(app, db):
    with app.app_context():
        a = track("email_verified", user_id=USER_ID)
        b = track("email_verified", user_id=USER_ID)
        c = track("email_verified", user_id="someone-else")
    actors = [db.events.find_one({"_id": i})["actor"] for i in (a, b, c)]
    assert actors[0] == actors[1] != actors[2]
    assert db.analytics_salts.count_documents({}) == 1


def test_salt_rotates_by_period_and_expires_after_overlap(db):
    day = utcnow()   # salts of past periods are already past their TTL
    later = day + datetime.timedelta(days=90)
    salt_a = tracking.current_salt(db, day, 90)
    salt_b = tracking.current_salt(db, later, 90)
    assert salt_a[0] != salt_b[0] and salt_a[1] != salt_b[1]
    assert tracking.actor_for(USER_ID, salt_a[1]) != tracking.actor_for(USER_ID, salt_b[1])
    start = db.analytics_salts.find_one({"_id": salt_a[0]})["valid_from"]
    assert tracking.current_salt(db, start + datetime.timedelta(days=89), 90) == salt_a   # same period
    doc = db.analytics_salts.find_one({"_id": salt_a[0]})
    assert doc["valid_from"] <= day < doc["valid_until"]
    assert doc["delete_at"] == doc["valid_until"] + tracking.SALT_OVERLAP


def test_salt_is_shared_across_processes(db):
    first = tracking.current_salt(db)
    tracking._salt_cache.clear()          # another process: nothing cached, reads the stored salt
    assert tracking.current_salt(db) == first


def test_anonymous_and_actorless_events(app, db):
    with app.app_context():
        anon = track("email_verified", anonymous_id="c0ffee-1234")
        none = track("email_verified")
    assert db.events.find_one({"_id": anon})["actor"] == "a:c0ffee-1234"
    assert db.events.find_one({"_id": none})["actor"] is None
    assert db.analytics_salts.count_documents({}) == 0


def test_locale_defaults_to_the_current_user(app, db):
    from flask import g
    with app.test_request_context():
        g.current_user = {"_id": USER_ID, "language": "es"}
        event_id = track("email_verified", user_id=USER_ID)
    assert db.events.find_one({"_id": event_id})["locale"] == "es"


def test_schema_violations_raise_in_tests_and_are_logged_in_production(app, db, caplog):
    with app.app_context():
        with pytest.raises(EventSchemaError):
            track("goal_created", {"title": "My secret goal"}, user_id=USER_ID)
        with pytest.raises(EventSchemaError):
            track("not_an_event", user_id=USER_ID)
        app.testing = False
        try:
            assert track("goal_created", {"title": "My secret goal"}, user_id=USER_ID) is None
        finally:
            app.testing = True
    assert db.events.count_documents({}) == 0
    assert "rejected by the schema" in caplog.text


def test_storage_failure_never_raises(app, db, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("mongo down")
    monkeypatch.setattr(tracking, "store_event", broken)
    with app.app_context():
        assert track("email_verified", user_id=USER_ID) is None


def test_track_goes_through_the_job_queue_when_a_broker_is_configured(app, db, monkeypatch):
    broker = broker_module.broker
    broker_module.set_app(APP)
    broker.flush_all()
    monkeypatch.setattr(broker_module, "broker", object())   # "Redis is configured": enqueue, don't write inline
    with app.app_context():
        event_id = track("check_in_recorded", {"action_id": "a1", "status": "done"}, user_id=USER_ID)
    assert db.events.count_documents({}) == 0                 # not written in the request
    message = broker.queues["analytics"].queue[0]
    assert USER_ID not in json.dumps(message.decode() if isinstance(message, bytes) else str(message))
    worker = Worker(broker, worker_timeout=50)
    worker.start()
    try:
        broker.join("analytics")
        worker.join()
    finally:
        worker.stop()
        broker.flush_all()
    doc = db.events.find_one({"_id": event_id})
    assert doc["props"] == {"action_id": "a1", "status": "done"}
    assert isinstance(doc["ts"], datetime.datetime)


def test_retried_job_does_not_duplicate(app, db):
    from jobs.analytics import record_analytics_event
    with app.app_context():
        event = tracking.build_event("email_verified", user_id=USER_ID)
        payload = dict(event, ts=event["ts"].isoformat())
        record_analytics_event.fn(payload)
        record_analytics_event.fn(payload)
    assert db.events.count_documents({}) == 1


def test_events_ttl_is_13_months(db):
    ttl = next(o for c, k, o in ANALYTICS_INDEXES if o["name"] == "ttl_events")
    assert datetime.timedelta(seconds=ttl["expireAfterSeconds"]) == tracking.RETENTION
    assert "ttl_events" in db.events.index_information()


# --- consent (I-14.05) -------------------------------------------------------------------

def test_without_consent_events_carry_no_actor(app, db):
    db.users.insert_one({"_id": USER_ID, "email": "x@example.com"})
    with app.app_context():
        no_doc = track("email_verified", user_id="unknown-user")
        no_consent = track("email_verified", user_id=USER_ID)
        db.users.update_one({"_id": USER_ID}, {"$set": {"analytics_consent": False}})
        withdrawn = track("email_verified", user_id=USER_ID, anonymous_id="sess-12345678")
    assert [db.events.find_one({"_id": i})["actor"] for i in (no_doc, no_consent, withdrawn)] == [
        None, None, "a:sess-12345678"]
    assert db.analytics_salts.count_documents({}) == 0
