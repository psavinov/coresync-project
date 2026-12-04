"""Snapshot retention by role (I-02.20): free keeps 4 / 30 days, advanced 52 / 365, premium unlimited; over-limit
snapshots are hidden for 30 days before deletion, and an upgrade within that time brings them back."""
import datetime as dt

import pytest
from freezegun import freeze_time

from conftest import default_role
from helpers import body, items
from jobs.scheduler import PERIODIC_JOBS
from rbac.assignments import grant, revoke
from report import retention, store

NOW = dt.datetime(2024, 6, 1, 12)


def snapshots(db, n, user_id="u1", every_days=1, start=NOW):
    """n bare snapshots, newest first at `start`, one every `every_days`."""
    docs = [{"_id": f"r{i}", "user_id": user_id, "created_at": start - dt.timedelta(days=i * every_days),
             "trigger": "manual", "algorithm_version": "2.0", "period": {}, "metrics": {}, "insights": {"problems": []}}
            for i in range(n)]
    db.reports.insert_many(docs)
    return [d["_id"] for d in docs]


def visible(db, user_id="u1"):
    return sorted(d["_id"] for d in db.reports.find({"user_id": user_id, **retention.VISIBLE}))


def test_free_keeps_the_newest_four(db, user):
    snapshots(db, 6)
    assert retention.apply_user(db, "u1", NOW) == {"hidden": 2, "restored": 0, "deleted": 0}
    assert visible(db) == ["r0", "r1", "r2", "r3"]
    assert db.reports.count_documents({"user_id": "u1"}) == 6                       # hidden, not deleted


def test_free_hides_snapshots_older_than_30_days(db, user):
    snapshots(db, 3, every_days=20)                                                    # 0, 20, 40 days old
    retention.apply_user(db, "u1", NOW)
    assert visible(db) == ["r0", "r1"]


@pytest.mark.parametrize("role, kept", [("advanced", 52), ("premium", 60)])
def test_paid_tiers_keep_more(db, user, role, kept):
    snapshots(db, 60, every_days=1)
    grant(db, "u1", role, granted_by="t")
    retention.apply_user(db, "u1", NOW)
    assert len(visible(db)) == kept


def test_premium_has_no_age_limit(db, user):
    snapshots(db, 3, every_days=400)
    grant(db, "u1", "premium", granted_by="t")
    retention.apply_user(db, "u1", NOW)
    assert len(visible(db)) == 3


def test_downgrade_never_deletes_immediately_and_reupgrade_restores(db, user):
    snapshots(db, 20, every_days=7)
    grant(db, "u1", "advanced", granted_by="t", now=NOW - dt.timedelta(days=200))
    retention.apply_user(db, "u1", NOW)
    assert len(visible(db)) == 20

    revoke(db, "u1", "advanced", revoked_by="t", now=NOW)                         # downgrade to free
    assert retention.apply_user(db, "u1", NOW)["deleted"] == 0
    assert visible(db) == ["r0", "r1", "r2", "r3"]                                 # 0–21 days old
    later = NOW + dt.timedelta(days=29)
    assert retention.apply_user(db, "u1", later)["deleted"] == 0                  # still inside the grace period

    grant(db, "u1", "advanced", granted_by="t", now=later)                        # re-upgrade within 30 days
    counts = retention.apply_user(db, "u1", later)
    assert counts["restored"] == 19 and counts["deleted"] == 0                  # r1–r3 aged out on day 29 too
    assert len(visible(db)) == 20


def test_deleted_after_the_grace_period(db, user):
    snapshots(db, 6)
    retention.apply_user(db, "u1", NOW)
    assert retention.apply_user(db, "u1", NOW + dt.timedelta(days=29, hours=23))["deleted"] == 0
    assert retention.apply_user(db, "u1", NOW + dt.timedelta(days=30))["deleted"] == 2
    assert db.reports.count_documents({"user_id": "u1"}) == 4


def test_new_snapshot_applies_the_limit_at_once(db, user):
    snapshots(db, 4, start=NOW - dt.timedelta(hours=1))
    with freeze_time(NOW):
        doc = store.create_snapshot(db, "u1", NOW.date())
    assert doc["_id"] in visible(db) and len(visible(db)) == 4 and "r3" not in visible(db)


def test_hidden_snapshots_are_invisible_in_the_api(client, db, user, headers):
    snapshots(db, 6)
    retention.apply_user(db, "u1", NOW)
    listed = items(client.get("/users/u1/reports?limit=50", headers=headers))
    assert [s["id"] for s in listed] == ["r0", "r1", "r2", "r3"]
    assert client.get("/users/u1/reports/r5", headers=headers).status_code == 404
    default_role(db, "premium")                                           # compare is a paid feature
    db.reports.update_one({"_id": "r5"}, {"$set": {"hidden_at": NOW}})        # premium would un-hide on the next run
    assert client.get("/users/u1/reports/compare?a=r0&b=r5", headers=headers).status_code == 404


def test_why_uses_the_latest_two_visible(client, db, user, headers):
    db.reports.insert_many([{"_id": "hidden-newest", "user_id": "u1", "created_at": NOW, "trigger": "manual",
                             "hidden_at": NOW}])
    data = body(client.get("/users/u1/reports/why", headers=headers))
    assert data == {"reasons": [], "a": None, "b": None}


def test_daily_job_covers_every_user(db, user, other_user):
    snapshots(db, 5)
    db.reports.insert_many([{"_id": f"o{i}", "user_id": "u2", "created_at": NOW - dt.timedelta(days=i),
                             "trigger": "manual"} for i in range(6)])
    totals = retention.run(db, NOW)
    assert totals == {"users": 2, "hidden": 3, "restored": 0, "deleted": 0}
    assert any(actor.actor_name == "apply_report_retention" for actor, _ in PERIODIC_JOBS)


