"""Best-time reminders (I-16.13): `ai/timing.py`, the `reschedule` use case and its endpoints."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from conftest import auth, default_role, insert_user, set_feature
from ai import timing
from util.time_util import local_now, utcnow

MADRID = ZoneInfo("Europe/Madrid")
URL = "/api/v1/users/u1/ai/reschedule"


def _log(action_id, day, local_hm, status="done", tz=MADRID, late_days=0):
    """A check-in for `day` (a date) made at `local_hm` local time, `late_days` after the occurrence."""
    h, m = local_hm
    local = dt.datetime.combine(day + dt.timedelta(days=late_days), dt.time(h, m), tzinfo=tz)
    ts = local.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return {"user_id": "u1", "action_id": action_id, "occurrence_date": day.isoformat(), "status": status,
            "created_at": ts, "updated_at": ts}


def _action(start=dt.datetime(2026, 10, 1, 7, 0), **extra):
    return {"_id": "walk", "summary": "Evening walk", "repeat": True, "repeat_rule": "daily", "start_date": start,
            **extra}


TODAY = dt.date(2026, 12, 6)


def _days(n):
    return [TODAY - dt.timedelta(days=i) for i in range(n)]


# --- timing ---------------------------------------------------------------------------------------------------

def test_best_time_is_the_rounded_median_of_same_day_check_ins():
    times = [(19, 20), (19, 35), (19, 25), (19, 40), (19, 30), (19, 10), (19, 45)]
    logs = [_log("walk", d, hm) for d, hm in zip(_days(7), times)]
    best = timing.best_time(_action(), logs, MADRID, TODAY)
    assert best == {"from": "07:00", "to": "19:30", "median": "19:30", "iqr": best["iqr"], "done": 7}
    assert best["iqr"] <= 30


def test_no_draft_without_enough_evidence_or_a_habit_time():
    few = [_log("walk", d, (19, 30)) for d in _days(5)]
    assert timing.best_time(_action(), few, MADRID, TODAY) is None                     # < 6 check-ins
    spread = [_log("walk", d, (h, 0)) for d, h in zip(_days(8), (8, 21, 12, 18, 9, 22, 14, 7))]
    assert timing.best_time(_action(), spread, MADRID, TODAY) is None                  # no habit time
    close = [_log("walk", d, (7, 30)) for d in _days(8)]
    assert timing.best_time(_action(), close, MADRID, TODAY) is None                   # only 30 min off
    skipped = [_log("walk", d, (19, 30), status="skipped") for d in _days(8)]
    assert timing.best_time(_action(), skipped, MADRID, TODAY) is None                 # skips say nothing
    assert timing.best_time(_action(start=dt.datetime(2026, 10, 1)), close, MADRID, TODAY) is None   # no time set


def test_late_logging_and_other_timezones():
    late = [_log("walk", d, (9, 0), late_days=1) for d in _days(10)]                   # logged the next morning
    assert timing.observed(_action(), late, MADRID, TODAY) == []
    tokyo = ZoneInfo("Asia/Tokyo")
    logs = [_log("walk", d, (19, 30), tz=tokyo) for d in _days(8)]
    assert timing.best_time(_action(), logs, tokyo, TODAY)["to"] == "19:30"            # the user's own clock
    old = [_log("walk", TODAY - dt.timedelta(days=60 + i), (19, 30)) for i in range(8)]
    assert timing.observed(_action(), old, MADRID, TODAY) == []                        # older than 8 weeks


def test_weekday_hint_only_for_weekly_actions_on_the_weakest_day():
    monday = dt.datetime(2026, 11, 2, 18, 0)                                           # a Monday
    rows = [{"expected": 8, "done": 1}] + [{"expected": 8, "done": 4}] * 2 + [{"expected": 8, "done": 7}] + \
        [{"expected": 8, "done": 4}] * 3
    pattern = {"weak_weekday": 0, "best_weekday": 3, "by_weekday": rows}
    weekly = _action(start=monday, repeat_rule="weekly")
    assert timing.weekday_hint(weekly, pattern) == {"from": 0, "to": 3, "from_rate": 12, "to_rate": 88}
    assert timing.weekday_hint(_action(start=monday), pattern) is None                 # daily
    assert timing.weekday_hint(_action(start=monday + dt.timedelta(days=1), repeat_rule="weekly"), pattern) is None
    assert timing.weekday_hint(weekly, {**pattern, "weak_weekday": None}) is None


# --- endpoint ---------------------------------------------------------------------------------------------------

@pytest.fixture
def walker(db):
    """Ada plans her walk for 07:00 but checks it in around 19:30 (Madrid)."""
    user = insert_user(db, timezone="Europe/Madrid", ai_opt_in=True, language="en")
    today = local_now(MADRID).date()
    db.values.insert_one({"_id": "val", "user_id": "u1", "title": "Health", "weight": 4})
    db.goals.insert_one({"_id": "goal", "user_id": "u1", "value_id": "val", "title": "Move more", "weight": 3})
    db.actions.insert_one({"_id": "walk", "user_id": "u1", "goal_id": "goal", "value_id": "val", "type": "min",
                           "summary": "Evening walk", "repeat": True, "repeat_rule": "daily", "notify": True,
                           "start_date": dt.datetime(2026, 10, 1, 7, 0), "end_date": dt.datetime(2027, 6, 1, 7, 30),
                           "version": 3})
    db.action_logs.insert_many([_log("walk", today - dt.timedelta(days=i), (19, 25 + i % 3 * 5)) for i in range(1, 9)])
    default_role(db, "advanced")
    return user


def test_advanced_gets_a_time_draft_with_what_it_needs_to_apply_it(client, db, walker):
    before = db.usage_counters.count_documents({}) if "usage_counters" in db.list_collection_names() else 0
    resp = client.get(URL, headers=auth("u1"))
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["kind"] == "draft" and data["use_case"] == "reschedule" and data["label"] == "ai_suggestion"
    [item] = data["output"]["items"]
    assert item["action_id"] == "walk" and item["kind"] == "time" and item["to_time"] == "19:30"
    assert "Evening walk" in item["text"] and "07:00" in item["text"]
    assert data["actions"]["walk"] == {"version": 3, "start_date": "2026-10-01T07:00:00", "goal_id": "goal", "value_id": "val",
                                       "summary": "Evening walk",
                                       "end_date": "2027-06-01T07:30:00", "duration_minutes": 30, "repeat": True, "repeat_rule": "daily"}
    after = db.usage_counters.count_documents({}) if "usage_counters" in db.list_collection_names() else 0
    assert after == before                                                             # no daily AI quota used


def test_gates(client, db, walker):
    default_role(db, "free")
    resp = client.get(URL, headers=auth("u1"))
    assert resp.status_code == 403 and resp.get_json()["code"] == "FEATURE_NOT_AVAILABLE"
    default_role(db, "premium")
    assert client.get(URL, headers=auth("u1")).status_code == 200
    set_feature(db, "premium", "ai.coaching", {"enabled": False})
    assert client.get(URL, headers=auth("u1")).status_code == 403
    set_feature(db, "premium", "ai.coaching", {"enabled": True})
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": False}})
    assert client.get(URL, headers=auth("u1")).get_json()["code"] == "AI_OPT_IN_REQUIRED"
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    insert_user(db, user_id="u2", email="bob@example.com", ai_opt_in=True)
    assert client.get(URL, headers=auth("u2")).status_code == 403                     # someone else's path
    from flags.service import bump_version
    db.flags.update_one({"_id": "ai_coaching"}, {"$set": {"enabled": False, "rollout": 0}}, upsert=True)
    bump_version(db)
    assert client.get(URL, headers=auth("u1")).status_code == 404


def test_not_now_hides_the_draft_for_28_days_and_undo_brings_it_back(client, db, walker):
    path = "/api/v1/users/u1/ai/drafts/reschedule/walk/dismiss"
    resp = client.put(path, headers=auth("u1"))
    assert resp.status_code == 200
    until = dt.datetime.fromisoformat(resp.get_json()["until"])
    assert dt.timedelta(days=27) < until - utcnow() <= dt.timedelta(days=28)
    assert client.get(URL, headers=auth("u1")).get_json()["output"]["items"] == []
    assert client.delete(path, headers=auth("u1")).status_code == 200
    assert client.get(URL, headers=auth("u1")).get_json()["output"]["items"][0]["action_id"] == "walk"
    assert client.put("/api/v1/users/u1/ai/drafts/reschedule/nope/dismiss", headers=auth("u1")).status_code == 404
    assert client.put("/api/v1/users/u1/ai/drafts/weekly_summary/walk/dismiss", headers=auth("u1")).status_code == 404


def test_context_carries_aggregates_only(client, db, walker):
    from ai import context as ctx
    with client.application.app_context():
        data = ctx.build(db, walker, local_now(MADRID).date(), "reschedule").data
        plain = ctx.build(db, walker, local_now(MADRID).date(), "report_explanation").data
    [(ref, times)] = data["timing"]["times"].items()
    assert times == {"planned": "07:00", "usual": times["usual"], "to": "19:30", "done": 8}
    assert "timing" not in plain                                                       # only coaching use cases
    assert "2026-" not in str(data["timing"])                                         # no raw timestamps


def test_weekly_summary_names_the_better_time(client, db, walker):
    from ai import service
    today = local_now(MADRID).date()
    with client.application.app_context():
        out = service.generate(db, walker, "weekly_summary", today=today)["output"]
    assert out["slipped"] and "Evening walk" in out["slipped"]          # today's walk isn't checked in yet
    assert "19:30" in out["suggestion"]


def test_demo_seed_script_makes_a_time_draft_and_refuses_outside_dev(client, db):
    from scripts import seed_coaching_demo as demo
    insert_user(db, email="advanced@coresync.me", timezone="Europe/Madrid")
    default_role(db, "advanced")
    lines = []
    assert demo.main(["--email", "advanced@coresync.me"], db=db, out=lines.append, err=lines.append,
                     config={"dev_mode": False}) == 2
    assert db.values.count_documents({}) == 0
    assert demo.main(["--email", "advanced@coresync.me"], db=db, out=lines.append, config={"dev_mode": True}) == 0
    assert demo.main(["--email", "advanced@coresync.me"], db=db, out=lines.append, config={"dev_mode": True}) == 0
    assert db.values.count_documents({"title": "Coaching demo"}) == 1                  # a rerun replaces, not adds
    [item] = client.get(URL, headers=auth("u1")).get_json()["output"]["items"]
    assert item["kind"] == "time" and item["to_time"] == "19:30"
    assert demo.main(["--email", "advanced@coresync.me", "--clear"], db=db, out=lines.append,
                     config={"dev_mode": True}) == 0
    assert db.actions.count_documents({}) == 0 and db.action_logs.count_documents({}) == 0
