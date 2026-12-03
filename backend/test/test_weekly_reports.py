"""Weekly automatic snapshot, Sunday 18:00 local (I-02.21)."""
import datetime as dt

import pytest
from freezegun import freeze_time

from report import weekly
from util.pubsub import InProcessPubSub, set_pubsub
from conftest import default_role


@pytest.fixture(autouse=True)
def paid_plan(db):
    """These tests cover the feature itself; the plan gate (I-07.14) is tested in test_rbac_wiring.py."""
    default_role(db, "premium")


@pytest.fixture
def ctx(app, db, user):
    set_pubsub(app, InProcessPubSub())
    db.users.update_one({"_id": "u1"}, {"$set": {"timezone": "Europe/Madrid"}})
    with app.app_context():
        yield
    set_pubsub(app, None)


def active(db, when):
    db.sessions.insert_one({"_id": f"s-{when.isoformat()}", "user_id": "u1", "last_used_at": when,
                            "expires_at": when + dt.timedelta(days=30)})


def test_dst_safe_sunday_18_local():
    # Madrid switches to summer time on Sunday 2026-03-29: 18:00 is 17:00 UTC before, 16:00 UTC on that day.
    assert weekly.next_run("Europe/Madrid", dt.datetime(2026, 3, 16, 9)) == dt.datetime(2026, 3, 22, 17, 0)
    assert weekly.next_run("Europe/Madrid", dt.datetime(2026, 3, 22, 17, 0)) == dt.datetime(2026, 3, 29, 16, 0)
    # and back on Sunday 2026-10-25
    assert weekly.next_run("Europe/Madrid", dt.datetime(2026, 10, 20, 9)) == dt.datetime(2026, 10, 25, 17, 0)
    assert weekly.next_run("America/New_York", dt.datetime(2026, 11, 1, 23, 0)) == dt.datetime(2026, 11, 8, 23, 0)


@freeze_time("2026-05-31 16:05:00")          # Sunday 18:05 in Madrid
def test_idempotent_per_user_per_week_and_notifies_once(db, ctx):
    active(db, dt.datetime(2026, 5, 30))
    run_at = dt.datetime(2026, 5, 31, 16, 0)
    first = weekly.create_weekly(db, "u1", run_at)
    assert isinstance(first, dict) and first["week"] == "2026-05-31" and first["trigger"] == "weekly"
    assert weekly.create_weekly(db, "u1", run_at) == "exists"
    assert db.reports.count_documents({"user_id": "u1", "trigger": "weekly"}) == 1
    assert db.notifications.count_documents({"user_id": "u1", "type": "report.ready"}) == 1


@freeze_time("2026-05-31 16:05:00")
def test_only_active_users_who_want_it(db, ctx):
    run_at = dt.datetime(2026, 5, 31, 16, 0)
    active(db, dt.datetime(2026, 4, 1))                                       # last seen two months ago
    assert weekly.create_weekly(db, "u1", run_at) == "inactive"
    active(db, dt.datetime(2026, 5, 29))
    db.users.update_one({"_id": "u1"}, {"$set": {"reports": {"auto_weekly": False}}})
    assert weekly.create_weekly(db, "u1", run_at) == "opted_out"
    assert weekly.create_weekly(db, "nobody", run_at) == "opted_out"
    assert db.reports.count_documents({}) == 0


@freeze_time("2026-05-27 10:00:00")
def test_schedules_and_dispatch(db, ctx, monkeypatch):
    from jobs import schedules, weekly_reports
    assert weekly.ensure_schedules(db) == 1 and weekly.ensure_schedules(db) == 0
    row = db.schedules.find_one({"kind": weekly.KIND, "user_id": "u1"})
    assert row["next_run_at"] == dt.datetime(2026, 5, 31, 16, 0) and row["tz"] == "Europe/Madrid"
    sent = []
    monkeypatch.setattr("jobs.enqueue", lambda actor, *args, **kw: sent.append((actor.actor_name, args, kw)))
    assert schedules.dispatch_due(db, weekly.KIND, weekly_reports.create_weekly_report,
                                  lambda r, now: weekly.next_run(r["tz"], now), now=dt.datetime(2026, 5, 31, 16, 1)) == 1
    assert sent == [("create_weekly_report", ("u1", "2026-05-31T16:00:00"),
                     {"idempotency_key": "weekly_report:u1:2026-05-31T16:00:00"})]
    assert db.schedules.find_one({"kind": weekly.KIND})["next_run_at"] == dt.datetime(2026, 6, 7, 16, 0)
    db.users.update_one({"_id": "u1"}, {"$set": {"reports": {"auto_weekly": False}}})
    weekly.ensure_schedules(db)
    assert db.schedules.count_documents({"kind": weekly.KIND}) == 0


@freeze_time("2026-05-31 16:05:00")
def test_job_entry_point(db, ctx):
    from jobs import weekly_reports
    active(db, dt.datetime(2026, 5, 30))
    report_id = weekly_reports.create_weekly_report.fn("u1", "2026-05-31T16:00:00")
    assert db.reports.find_one({"_id": report_id})["week"] == "2026-05-31"
    assert weekly_reports.create_weekly_report.fn("u1", "2026-05-31T16:00:00") == "exists"
