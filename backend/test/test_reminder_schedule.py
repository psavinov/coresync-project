"""Next reminder fire time and its maintenance (I-08.11)."""
import datetime as dt
import importlib
from zoneinfo import ZoneInfo

from freezegun import freeze_time

from helpers import action_doc, goal_doc, value_doc
from util.reminder_schedule import next_fire_at, resync_user, sync_action

MADRID, NY = ZoneInfo("Europe/Madrid"), ZoneInfo("America/New_York")


def daily(**extra):
    return action_doc(repeat=True, repeat_rule="daily", start_date=dt.datetime(2024, 3, 1, 9, 0), end_date=None, **extra)


def test_daily_fires_at_local_time_across_spring_forward():
    # Madrid: UTC+1 until 2024-03-31 02:00, then UTC+2. 09:00 local = 08:00 UTC, then 07:00 UTC.
    a = daily()
    assert next_fire_at(a, MADRID, dt.datetime(2024, 3, 30, 9, 0)) == dt.datetime(2024, 3, 31, 7, 0)
    assert next_fire_at(a, MADRID, dt.datetime(2024, 3, 30, 7, 0)) == dt.datetime(2024, 3, 30, 8, 0)


def test_daily_across_fall_back():
    # New York: EDT (UTC-4) until 2024-11-03 02:00, then EST (UTC-5).
    a = daily()
    assert next_fire_at(a, NY, dt.datetime(2024, 11, 2, 14, 0)) == dt.datetime(2024, 11, 3, 14, 0)
    assert next_fire_at(a, NY, dt.datetime(2024, 11, 2, 12, 0)) == dt.datetime(2024, 11, 2, 13, 0)


def test_times_in_the_gap_and_the_overlap():
    gap = action_doc(start_date=dt.datetime(2024, 3, 31, 2, 30), end_date=None)        # doesn't exist in Madrid
    assert next_fire_at(gap, MADRID, dt.datetime(2024, 3, 30)) == dt.datetime(2024, 3, 31, 1, 30)   # = 03:30 CEST
    twice = action_doc(start_date=dt.datetime(2024, 11, 3, 1, 30), end_date=None)      # happens twice in NY
    assert next_fire_at(twice, NY, dt.datetime(2024, 11, 3)) == dt.datetime(2024, 11, 3, 5, 30)     # first: EDT


def test_weekly_monthly_one_off_and_ended():
    weekly = action_doc(repeat=True, repeat_rule="weekly", start_date=dt.datetime(2024, 5, 1, 18, 0), end_date=None)
    assert next_fire_at(weekly, MADRID, dt.datetime(2024, 5, 2)) == dt.datetime(2024, 5, 8, 16, 0)
    monthly = action_doc(repeat=True, repeat_rule="monthly", start_date=dt.datetime(2024, 1, 31, 8, 0), end_date=None)
    assert next_fire_at(monthly, ZoneInfo("UTC"), dt.datetime(2024, 2, 1)) == dt.datetime(2024, 2, 29, 8, 0)
    one_off = action_doc()                                                              # 2024-05-10 09:00
    assert next_fire_at(one_off, ZoneInfo("UTC"), dt.datetime(2024, 5, 1)) == dt.datetime(2024, 5, 10, 9, 0)
    assert next_fire_at(one_off, ZoneInfo("UTC"), dt.datetime(2024, 5, 11)) is None
    assert next_fire_at(action_doc(start_date=None), ZoneInfo("UTC"), dt.datetime(2024, 5, 1)) is None


def test_sync_removes_rows_that_should_not_remind(db):
    a = daily()
    assert sync_action(db, a, MADRID, dt.datetime(2024, 3, 30, 9)) == dt.datetime(2024, 3, 31, 7, 0)
    row = db.reminder_schedule.find_one({"_id": "a1"})
    assert row["local_time"] == "09:00" and row["tz"] == "Europe/Madrid" and row["user_id"] == "u1"
    assert sync_action(db, {**a, "notify": False}, MADRID) is None
    assert db.reminder_schedule.count_documents({}) == 0


@freeze_time("2024-05-01 06:00:00")
def test_endpoints_keep_the_schedule_up_to_date(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    row = lambda: db.reminder_schedule.find_one({"_id": "a1"})  # noqa: E731
    payload = {"goal_id": "g1", "summary": "Run", "type": "min", "notify": True, "repeat": True, "repeat_rule": "daily",
               "start_date": "2024-05-01T08:00:00"}
    created = client.post("/users/u1/actions", headers=headers, json=payload)
    assert created.status_code in (200, 201)
    aid = created.get_json()["_id"]
    row = lambda: db.reminder_schedule.find_one({"_id": aid})  # noqa: E731
    assert row()["next_fire_at"] == dt.datetime(2024, 5, 1, 8, 0)          # user has no timezone → UTC
    client.patch(f"/users/u1/actions/{aid}", headers=headers, json={"start_date": "2024-05-01T05:00:00"})
    assert row()["next_fire_at"] == dt.datetime(2024, 5, 2, 5, 0)           # 05:00 today has passed
    client.patch("/users/u1", headers=headers, json={"timezone": "Europe/Madrid"})
    assert row()["next_fire_at"] == dt.datetime(2024, 5, 2, 3, 0) and row()["tz"] == "Europe/Madrid"
    client.post(f"/users/u1/actions/{aid}/archive", headers=headers)
    assert row() is None
    client.post(f"/users/u1/actions/{aid}/restore", headers=headers)
    assert row() is not None
    client.post("/users/u1/goals/g1/archive", headers=headers)
    assert row() is None
    client.post("/users/u1/goals/g1/restore", headers=headers)
    assert row() is not None
    client.patch(f"/users/u1/actions/{aid}", headers=headers, json={"notify": False})
    assert row() is None
    client.patch(f"/users/u1/actions/{aid}", headers=headers, json={"notify": True})
    client.delete(f"/users/u1/actions/{aid}", headers=headers)
    assert row() is None


def test_resync_and_migration_backfill(db):
    db.users.update_one({"_id": "u1"}, {"$set": {"timezone": "Europe/Madrid"}}, upsert=True)
    db.actions.insert_many([daily(_id="a1"), daily(_id="a2", notify=False),
                            daily(_id="a3", archived_at=dt.datetime(2024, 1, 1))])
    with freeze_time("2024-03-30 12:00:00"):
        importlib.import_module("migrations.versions.0016_reminder_schedule").up(db)
        assert [r["_id"] for r in db.reminder_schedule.find()] == ["a1"]
        assert resync_user(db, "u1", NY) == 1
    assert db.reminder_schedule.find_one({"_id": "a1"})["tz"] == "America/New_York"


@freeze_time("2024-01-10 12:00:00")
def test_account_follows_the_browser_time_zone(client, db, headers):
    """B-090: the X-Timezone header is saved on the account and the reminders move with it."""
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    ny = {**headers, "X-Timezone": "America/New_York"}
    payload = {"goal_id": "g1", "summary": "Call", "type": "min", "notify": True, "repeat": False,
               "start_date": "2024-01-11T10:00:00", "end_date": "2024-01-11T11:00:00"}
    aid = client.post("/users/u1/actions", headers=ny, json=payload).get_json()["_id"]
    assert db.users.find_one({"_id": "u1"})["timezone"] == "America/New_York"
    row = db.reminder_schedule.find_one({"_id": aid})
    assert row["tz"] == "America/New_York" and row["next_fire_at"] == dt.datetime(2024, 1, 11, 15, 0)
    client.get("/users/u1/actions", headers={**headers, "X-Timezone": "Asia/Tokyo"})   # travel
    row = db.reminder_schedule.find_one({"_id": aid})
    assert db.users.find_one({"_id": "u1"})["timezone"] == "Asia/Tokyo"
    assert row["tz"] == "Asia/Tokyo" and row["next_fire_at"] == dt.datetime(2024, 1, 11, 1, 0)
    client.get("/users/u1/actions", headers={**headers, "X-Timezone": "Not/AZone"})    # ignored
    assert db.users.find_one({"_id": "u1"})["timezone"] == "Asia/Tokyo"
