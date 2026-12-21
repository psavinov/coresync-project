"""`python -m scripts.seed_coaching_demo --email … [--scenario times]` (run from backend/src): test data for the AI
coaching cards on Today (plans/16-ai-coach-v2.md), for manual test plans and the E2E specs.

Check-ins carry the time they were made, which no tester can fake through the app, so this writes them directly:

* `times` (I-16.13): a "Coaching demo · Evening walk" action planned daily at 07:00 whose last 8 days were checked in
  around 19:30 local time, so "Move to 19:30" appears.
* `risk` (I-16.14): a "Coaching demo · Read 20 pages" action, daily for 6 weeks and done only 4 times, so it shows as
  "At risk this week" (with "Open the goal": no better time is known for it).
* `reasons` (I-16.15): a "Coaching demo · Stretch" action, daily for 3 weeks, done except the last 3 days, skipped
  with "Forgot" twice and "No time" once, so the Coach asks "Would a reminder help?" (with "Set a reminder").

Everything it creates sits under a value "Coaching demo" (titles start with "Coaching demo"), and a rerun first
removes what the previous run made. The account must exist; it is opted in to AI suggestions. Refuses to run unless
DEV_MODE is on or `--yes-test-data` is given (never on production data).
"""
import argparse
import datetime as dt
import sys
import uuid

from scripts._cli import find_user
from util.reminder_schedule import user_timezone
from util.time_util import UTC, utcnow

PREFIX = "Coaching demo"
SCENARIOS = ("times", "risk", "reasons")


def _id():
    return uuid.uuid4().hex


def _at(day, hh, mm, tz):
    """Naive UTC for a local wall-clock time on `day` in the user's timezone."""
    return dt.datetime.combine(day, dt.time(hh, mm), tzinfo=tz).astimezone(UTC).replace(tzinfo=None)


def clear(db, user_id):
    value_ids = [v["_id"] for v in db.values.find({"user_id": user_id, "title": PREFIX}, {"_id": 1})]
    action_ids = [a["_id"] for a in db.actions.find({"user_id": user_id, "value_id": {"$in": value_ids}}, {"_id": 1})]
    db.action_logs.delete_many({"user_id": user_id, "action_id": {"$in": action_ids}})
    db.insight_dismissals.delete_many({"user_id": user_id, "entity_id": {"$in": action_ids}})
    db.reminder_schedule.delete_many({"user_id": user_id, "action_id": {"$in": action_ids}})
    db.actions.delete_many({"_id": {"$in": action_ids}})
    db.goals.delete_many({"user_id": user_id, "value_id": {"$in": value_ids}})
    db.values.delete_many({"_id": {"$in": value_ids}})
    db.ai_cache.delete_many({"user_id": user_id})


def _base(db, user_id, now):
    value_id, goal_id = _id(), _id()
    db.values.insert_one({"_id": value_id, "user_id": user_id, "title": PREFIX, "weight": 4, "create_date": now,
                          "last_modified_date": now, "version": 0})
    db.goals.insert_one({"_id": goal_id, "user_id": user_id, "value_id": value_id, "title": f"{PREFIX} · Move more",
                         "weight": 3, "min": "Walk twice a week", "mid": "Walk most days", "max": "Walk every day",
                         "create_date": now, "last_modified_date": now, "version": 0})
    return value_id, goal_id


def _action(db, user_id, value_id, goal_id, summary, start, now, **extra):
    action_id = _id()
    db.actions.insert_one({"_id": action_id, "user_id": user_id, "value_id": value_id, "goal_id": goal_id,
                           "summary": f"{PREFIX} · {summary}", "type": "min", "repeat": True, "repeat_rule": "daily",
                           "notify": False, "google": False, "start_date": start, "create_date": now,
                           "last_modified_date": now, "version": 0, **extra})
    return action_id


def _log(db, user_id, action_id, value_id, goal_id, day, status, made_at, reason=None):
    db.action_logs.insert_one({"_id": _id(), "user_id": user_id, "action_id": action_id, "goal_id": goal_id,
                               "value_id": value_id, "occurrence_date": day.isoformat(), "status": status,
                               "note": None, "reason": reason, "created_at": made_at, "updated_at": made_at})


def times(db, user, value_id, goal_id, today, tz, now):
    start = dt.datetime.combine(today - dt.timedelta(days=30), dt.time(7, 0))
    action_id = _action(db, user["_id"], value_id, goal_id, "Evening walk", start, now)
    for i, minute in zip(range(1, 9), (20, 35, 25, 40, 30, 15, 45, 30)):
        day = today - dt.timedelta(days=i)
        _log(db, user["_id"], action_id, value_id, goal_id, day, "done", _at(day, 19, minute, tz))
    return action_id


def risk(db, user, value_id, goal_id, today, tz, now):
    start = dt.datetime.combine(today - dt.timedelta(days=42), dt.time(21, 0))
    action_id = _action(db, user["_id"], value_id, goal_id, "Read 20 pages", start, now)
    for i in (3, 11, 20, 33):
        day = today - dt.timedelta(days=i)
        _log(db, user["_id"], action_id, value_id, goal_id, day, "done", _at(day, 21, 10, tz))
    return action_id


def reasons(db, user, value_id, goal_id, today, tz, now):
    start = dt.datetime.combine(today - dt.timedelta(days=21), dt.time(22, 0))
    action_id = _action(db, user["_id"], value_id, goal_id, "Stretch", start, now)
    for i in range(1, 22):
        day = today - dt.timedelta(days=i)
        skip = {1: "forgot", 2: "time", 3: "forgot"}.get(i)
        _log(db, user["_id"], action_id, value_id, goal_id, day, "skipped" if skip else "done", _at(day, 22, 5, tz),
             reason=skip)
    return action_id


def main(argv=None, db=None, out=print, err=None, config=None):
    err = err or (lambda line: print(line, file=sys.stderr))
    parser = argparse.ArgumentParser(prog="python -m scripts.seed_coaching_demo", description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--scenario", action="append", choices=SCENARIOS, help="default: all")
    parser.add_argument("--clear", action="store_true", help="only remove the demo data")
    parser.add_argument("--yes-test-data", action="store_true", help="run without DEV_MODE (test stacks only)")
    args = parser.parse_args(argv)
    if config is None:
        from config import load_config
        config = load_config()
    if not (config.get("dev_mode") or args.yes_test_data):
        err("Refusing: DEV_MODE is off. This writes test data; pass --yes-test-data on a test stack only.")
        return 2
    if db is None:
        from scripts._db import connect
        db = connect()
    user = find_user(db, args.email)
    if user is None:
        err("No account with that email.")
        return 1
    clear(db, user["_id"])
    if args.clear:
        out(f"Removed the coaching demo data of {args.email}.")
        return 0
    now = utcnow()
    tz = user_timezone(user)
    today = dt.datetime.now(tz).date()
    db.users.update_one({"_id": user["_id"]}, {"$set": {"ai_opt_in": True}})
    value_id, goal_id = _base(db, user["_id"], now)
    made = {}
    for name in args.scenario or SCENARIOS:
        made[name] = globals()[name](db, user, value_id, goal_id, today, tz, now)
    out(f"Coaching demo for {args.email} ({tz.key}): " + ", ".join(f"{k} → action {v}" for k, v in made.items()))
    out("Opted in to AI suggestions. Open Today (plan Advanced or Premium) to see the Coach card.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
