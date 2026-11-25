"""Per-user scheduling helper (plans/11 I-12.09)."""
import datetime as dt

import pytest
from dramatiq import Worker

from conftest import APP
from jobs import job
from jobs import runtime
from jobs.schedules import (claim_due, complete, dispatch_due, next_daily_run, next_weekly_run,
                            remove_schedule, upsert_schedule)

SUNDAY = 6


@pytest.mark.parametrize("after, tz, expected", [
    # Madrid is UTC+1 in winter, UTC+2 in summer: 18:00 local stays 18:00 local.
    (dt.datetime(2026, 1, 10, 12), "Europe/Madrid", dt.datetime(2026, 1, 10, 17)),
    (dt.datetime(2026, 7, 10, 12), "Europe/Madrid", dt.datetime(2026, 7, 10, 16)),
    (dt.datetime(2026, 1, 10, 17), "Europe/Madrid", dt.datetime(2026, 1, 11, 17)),   # strictly after
    # 18:00 New York (UTC-5) is 23:00 UTC; at exactly 23:00 → next day.
    (dt.datetime(2026, 1, 10, 23), "America/New_York", dt.datetime(2026, 1, 11, 23)),
])
def test_next_daily_run(after, tz, expected):
    assert next_daily_run(after, tz, 18) == expected


def test_weekly_run_across_spring_dst_change():
    # Europe DST starts Sunday 2026-03-29. Previous Sunday 18:00 = 17:00 UTC, that Sunday = 16:00 UTC.
    first = next_weekly_run(dt.datetime(2026, 3, 20), "Europe/Madrid", SUNDAY, 18)
    assert first == dt.datetime(2026, 3, 22, 17)
    second = next_weekly_run(first, "Europe/Madrid", SUNDAY, 18)
    assert second == dt.datetime(2026, 3, 29, 16)


def test_nonexistent_local_time_still_fires_once():
    # 02:30 doesn't exist in Madrid on 2026-03-29.
    run = next_daily_run(dt.datetime(2026, 3, 29, 0), "Europe/Madrid", 2, 30)
    assert dt.datetime(2026, 3, 29, 0) < run < dt.datetime(2026, 3, 29, 2)
    assert next_daily_run(run, "Europe/Madrid", 2, 30) == dt.datetime(2026, 3, 30, 0, 30)


def test_ambiguous_local_time_fires_once_per_day():
    # 02:30 happens twice in Madrid on 2026-10-25; we fire on the first one only.
    run = next_daily_run(dt.datetime(2026, 10, 24, 23), "Europe/Madrid", 2, 30)
    assert run == dt.datetime(2026, 10, 25, 0, 30)
    assert next_daily_run(run, "Europe/Madrid", 2, 30) == dt.datetime(2026, 10, 26, 1, 30)


def test_claim_is_leased(db):
    now = dt.datetime(2026, 1, 1, 12)
    upsert_schedule(db, "weekly", "u1", now - dt.timedelta(minutes=1))
    row = claim_due(db, "weekly", now)
    assert row["user_id"] == "u1"
    assert claim_due(db, "weekly", now) is None                         # leased by the first dispatcher
    assert claim_due(db, "weekly", now + dt.timedelta(minutes=6))       # lease expired (crash)
    complete(db, row, now + dt.timedelta(days=7))
    assert claim_due(db, "weekly", now + dt.timedelta(minutes=10)) is None


def test_not_due_rows_are_ignored_and_remove(db):
    now = dt.datetime(2026, 1, 1, 12)
    upsert_schedule(db, "weekly", "u1", now + dt.timedelta(hours=1))
    assert claim_due(db, "weekly", now) is None
    remove_schedule(db, "weekly", "u1")
    assert db.schedules.count_documents({}) == 0


RUNS = []


@job(queue="sched_test")
def per_user_job(user_id, run_at):
    RUNS.append((user_id, run_at))


def test_dispatch_due_enqueues_once_and_advances(db):
    runtime.set_app(APP)
    broker = runtime.broker
    broker.flush_all()
    RUNS.clear()
    worker = Worker(broker, worker_timeout=50)
    worker.start()
    try:
        now = dt.datetime(2026, 3, 22, 17, 0, 30)
        upsert_schedule(db, "weekly", "u1", dt.datetime(2026, 3, 22, 17), tz="Europe/Madrid")
        upsert_schedule(db, "weekly", "u2", dt.datetime(2026, 3, 22, 18), tz="Europe/Madrid")   # not due

        def next_run(row, now):
            return next_weekly_run(row["next_run_at"], row["tz"], SUNDAY, 18)

        assert dispatch_due(db, "weekly", per_user_job, next_run, now) == 1
        assert dispatch_due(db, "weekly", per_user_job, next_run, now) == 0
        broker.join("sched_test")
        assert RUNS == [("u1", "2026-03-22T17:00:00")]
        assert db.schedules.find_one({"user_id": "u1"})["next_run_at"] == dt.datetime(2026, 3, 29, 16)
    finally:
        worker.stop()
        broker.flush_all()


def test_schedule_indexes_exist(db):
    names = set(db.schedules.index_information())
    assert {"uniq_kind_user", "kind_next_run"} <= names
