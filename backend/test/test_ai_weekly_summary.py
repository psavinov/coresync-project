"""Weekly AI review summary (I-16.09): queued after the weekly snapshot, generated for active opted-in users only,
stored on the report, announced in the app (email via digests), shown by GET /users/<id>/ai/weekly-summary."""
import datetime as dt

import pytest
from ai_fixtures import seed
from freezegun import freeze_time

from ai import access, weekly as ai_weekly
from conftest import auth, default_role, insert_user, set_limit
from flags.service import bump_version
from report import weekly
from util.pubsub import InProcessPubSub, set_pubsub

RUN_AT = dt.datetime(2026, 12, 6, 18, 0)              # Sunday 18:00 in Lisbon (UTC+0 in winter)


@pytest.fixture
def ctx(app, db):
    seed(db)                                          # u1 "Ada", Europe/Lisbon, a week of check-ins up to 2026-12-06
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    db.sessions.insert_one({"_id": "s1", "user_id": "u1", "last_used_at": dt.datetime(2026, 12, 5),
                            "expires_at": dt.datetime(2027, 1, 5)})
    default_role(db, "premium")
    set_pubsub(app, InProcessPubSub())
    with app.app_context():
        yield
    set_pubsub(app, None)


@pytest.fixture
def queued(monkeypatch):
    sent = []
    monkeypatch.setattr("jobs.enqueue", lambda actor, *args, **kw: sent.append((actor.actor_name, args, kw)))
    return sent


def snapshot(db):
    doc = weekly.create_weekly(db, "u1", RUN_AT)
    assert isinstance(doc, dict), doc
    return doc


@freeze_time("2026-12-06 18:05:00")
def test_snapshot_queues_the_job_which_stores_and_announces_a_short_recap(db, ctx, queued):
    from jobs import ai as ai_jobs
    doc = snapshot(db)
    assert queued == [("create_weekly_ai_summary", ("u1", doc["_id"]), {"idempotency_key": f"ai-weekly:{doc['_id']}"})]

    assert ai_jobs.create_weekly_ai_summary.fn("u1", doc["_id"]) == "stored"
    summary = db.reports.find_one({"_id": doc["_id"]})["ai_summary"]
    out = summary["output"]
    assert summary["kind"] == "draft" and summary["label"] == "ai_suggestion" and summary["language"] == "en"
    assert out["went_well"] and out["suggestion"]                               # what went well + one suggestion
    sentences = sum(1 for part in (out["went_well"], out["slipped"], out["suggestion"]) if part)
    assert 2 <= sentences <= 4
    note = db.notifications.find_one({"user_id": "u1", "type": "insight.new"})
    assert note["i18n"]["code"] == "AI_WEEKLY_SUMMARY" and note["data"]["report_id"] == doc["_id"]

    assert ai_weekly.create_summary(db, "u1", doc["_id"]) == "exists"           # idempotent
    assert db.notifications.count_documents({"type": "insight.new"}) == 1


@freeze_time("2026-12-06 18:05:00")
def test_only_active_opted_in_users_on_a_plan_with_ai(db, ctx, queued):
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": False}})
    doc = snapshot(db)
    assert queued == []                                                         # not even queued
    assert ai_weekly.create_summary(db, "u1", doc["_id"]) == "not_opted_in"

    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    default_role(db, "free")
    set_limit(db, "free", "ai.requests_per_day", 0)
    assert ai_weekly.create_summary(db, "u1", doc["_id"]) == "not_in_plan"
    default_role(db, "advanced")                                                # 10 drafts a day: included

    db.sessions.update_one({"_id": "s1"}, {"$set": {"last_used_at": dt.datetime(2026, 10, 1)}})
    assert ai_weekly.create_summary(db, "u1", doc["_id"]) == "inactive"
    db.sessions.update_one({"_id": "s1"}, {"$set": {"last_used_at": dt.datetime(2026, 12, 5)}})

    db.flags.update_one({"_id": access.KILL_SWITCH}, {"$set": {"enabled": True}})
    bump_version(db)
    assert ai_weekly.create_summary(db, "u1", doc["_id"]) == "killed"
    assert "ai_summary" not in db.reports.find_one({"_id": doc["_id"]})
    assert db.notifications.count_documents({"type": "insight.new"}) == 0
    assert ai_weekly.create_summary(db, "u1", "nope") == "missing"


@freeze_time("2026-12-06 18:05:00")
def test_job_does_not_use_the_daily_quota(db, ctx, queued):
    from rbac import usage
    default_role(db, "advanced")
    doc = snapshot(db)
    assert isinstance(ai_weekly.create_summary(db, "u1", doc["_id"]), dict)
    assert usage.usage(db, "u1", access.QUOTA) == 0


@freeze_time("2026-12-06 18:05:00")
def test_endpoint_returns_the_latest_fresh_summary_for_opted_in_users(client, db, ctx, queued):
    resp = client.get("/api/v1/users/u1/ai/weekly-summary", headers=auth("u1"))
    assert resp.status_code == 200 and resp.get_json() == {"summary": None}
    doc = snapshot(db)
    ai_weekly.create_summary(db, "u1", doc["_id"])
    body = client.get("/api/v1/users/u1/ai/weekly-summary", headers=auth("u1")).get_json()["summary"]
    assert body["report_id"] == doc["_id"] and body["week"] == "2026-12-06" and body["kind"] == "draft"
    assert body["output"]["suggestion"]
    insert_user(db, user_id="u2", email="bob@example.com", ai_opt_in=True)
    assert client.get("/api/v1/users/u1/ai/weekly-summary", headers=auth("u2")).status_code == 403

    with freeze_time("2026-12-15 10:00:00"):                                    # 9 days later: stale
        assert client.get("/api/v1/users/u1/ai/weekly-summary", headers=auth("u1")).get_json() == {"summary": None}

    # Withdrawing AI consent hides and deletes the stored recaps.
    client.post("/users/u1/consents", json={"kind": "ai_suggestions", "granted": False}, headers=auth("u1"))
    assert client.get("/api/v1/users/u1/ai/weekly-summary", headers=auth("u1")).get_json() == {"summary": None}
    assert "ai_summary" not in db.reports.find_one({"_id": doc["_id"]})


def test_digest_has_a_line_in_every_language():
    from notifications.digests import LINES
    assert all(LINES[lang]["AI_WEEKLY_SUMMARY"] for lang in ("en", "ru", "es"))
