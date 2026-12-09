"""Data retention jobs (I-13.12)."""
import datetime as dt
import importlib

from freezegun import freeze_time

from conftest import insert_user
from util import retention

NOW = dt.datetime(2026, 11, 26, 4, 0)


def ago(days):
    return NOW - dt.timedelta(days=days)


def test_warn_at_18_months_then_delete_at_24_after_notice(app, db, outbox):
    insert_user(db, "fresh", "fresh@example.com", last_active_at=ago(30))
    insert_user(db, "idle", "idle@example.com", last_active_at=ago(560))
    insert_user(db, "gone", "gone@example.com", last_active_at=ago(800))
    db.values.insert_one({"_id": "v-gone", "user_id": "gone", "title": "x", "weight": 1})
    with app.app_context():
        dry = retention.run(db, NOW, dry_run=True)
        assert sorted(dry["warned"]) == ["gone", "idle"] and dry["deleted"] == []
        assert outbox == [] and db.users.find_one({"_id": "idle"}).get("retention_warned_at") is None
        first = retention.run(db, NOW)
        assert sorted(first["warned"]) == ["gone", "idle"] and first["deleted"] == []
        assert {m["To"] for m in outbox} == {"idle@example.com", "gone@example.com"}
        assert all("will be deleted" in m["Subject"] for m in outbox)
        # 24 months + warned at least 30 days ago → deleted with all their data
        assert retention.run(db, NOW + dt.timedelta(days=10))["deleted"] == []          # notice period
        later = retention.run(db, NOW + dt.timedelta(days=31))
    assert later["deleted"] == ["gone"]
    assert db.users.find_one({"_id": "gone"}) is None and db.values.count_documents({"user_id": "gone"}) == 0
    assert db.users.find_one({"_id": "fresh"}) is not None and db.users.find_one({"_id": "idle"}) is not None


def test_users_waiting_out_the_notice_do_not_fill_the_batch(app, db, outbox, monkeypatch):
    """SF-034: a full batch of already-warned users (18–24 months, still in notice) used to be returned every day,
    so newer inactive accounts were never warned and due ones never deleted."""
    monkeypatch.setattr(retention, "BATCH", 2)
    for n in range(3):
        insert_user(db, f"waiting{n}", f"waiting{n}@example.com", last_active_at=ago(700 - n), retention_warned_at=ago(5))
    insert_user(db, "new", "new@example.com", last_active_at=ago(560))
    insert_user(db, "due", "due@example.com", last_active_at=ago(800), retention_warned_at=ago(40))
    with app.app_context():
        report = retention.run(db, NOW)
    assert report["deleted"] == ["due"] and report["warned"] == ["new"]
    assert {m["To"] for m in outbox} == {"new@example.com"}
    assert all(db.users.find_one({"_id": f"waiting{n}"})["retention_warned_at"] == ago(5) for n in range(3))


def test_activity_clears_the_warning(app, db):
    insert_user(db, "idle", "idle@example.com", last_active_at=ago(560), retention_warned_at=ago(5))
    retention.touch(db, "idle", NOW)
    user = db.users.find_one({"_id": "idle"})
    assert user["last_active_at"] == NOW and "retention_warned_at" not in user
    retention.touch(db, "idle", NOW + dt.timedelta(hours=2))                         # at most daily
    assert db.users.find_one({"_id": "idle"})["last_active_at"] == NOW


def test_login_and_refresh_record_activity(client, db, user):
    from test_security_alerts import FIREFOX_MAC, login
    with freeze_time("2026-11-26 10:00:00"):
        login(client, FIREFOX_MAC)
    assert db.users.find_one({"_id": "u1"})["last_active_at"] == dt.datetime(2026, 11, 26, 10, 0)


def test_operational_records_are_purged(app, db):
    db.deliveries.insert_many([{"_id": "old", "notification_id": "n1", "channel": "email", "updated_at": ago(100)},
                               {"_id": "new", "notification_id": "n2", "channel": "email", "updated_at": ago(5)}])
    db.job_runs.insert_many([{"_id": "j-old", "finished_at": ago(40)}, {"_id": "j-new", "finished_at": ago(1)}])
    with app.app_context():
        assert retention.run(db, NOW, dry_run=True)["purged"] == {"deliveries": 1, "job_runs": 1, "support_tickets": 0}
        assert db.deliveries.count_documents({}) == 2
        retention.run(db, NOW)
    assert [d["_id"] for d in db.deliveries.find()] == ["new"] and [d["_id"] for d in db.job_runs.find()] == ["j-new"]


def test_orphan_support_tickets_expire_a_year_after_the_last_message(app, db):
    """SF-036: tickets without an account have an end date; account tickets go with the account."""
    db.support_tickets.insert_many([
        {"_id": "orphan-old", "ref": "TA0001", "user_id": None, "email": "x@example.org", "last_message_at": ago(400)},
        {"_id": "orphan-new", "ref": "TA0002", "user_id": None, "email": "y@example.org", "last_message_at": ago(200)},
        {"_id": "account-old", "ref": "TA0003", "user_id": "u1", "email": "u@example.org", "last_message_at": ago(900)},
    ])
    with app.app_context():
        assert retention.run(db, NOW, dry_run=True)["purged"]["support_tickets"] == 1
        retention.run(db, NOW)
    assert sorted(t["_id"] for t in db.support_tickets.find()) == ["account-old", "orphan-new"]


def test_audit_log_expires_after_two_years(db):
    """SF-036: migration 0057 puts a TTL on audit_log.at."""
    ttl = {i["name"]: i for i in db.audit_log.list_indexes()}["ttl_audit_log"]
    assert dict(ttl["key"]) == {"at": 1} and ttl["expireAfterSeconds"] == 730 * 86400


def test_migration_backfills_last_active(db):
    m = importlib.import_module("migrations.versions.0023_users_last_active")
    insert_user(db, "a", "a@example.com")
    db.users.update_one({"_id": "a"}, {"$unset": {"last_active_at": ""}})
    db.sessions.insert_one({"_id": "s", "user_id": "a", "last_used_at": dt.datetime(2026, 3, 1),
                            "expires_at": dt.datetime(2099, 1, 1)})
    m.up(db)
    assert db.users.find_one({"_id": "a"})["last_active_at"] == dt.datetime(2026, 3, 1)


def test_job_entry_point(app, db):
    from jobs import retention as job
    with app.app_context():
        assert job.apply_retention.fn(dry_run=True) == {"warned": 0, "deleted": 0, "purged": {"deliveries": 0, "job_runs": 0, "support_tickets": 0}}
