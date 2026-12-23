#!/usr/bin/env python3
"""Create N ready-to-use test users in the local stack: verified, on the plan you choose, with values, goals, actions
and weeks of check-ins. How to use it: testplans/test-users/README.md.

    backend/.venv/bin/python testplans/test-users/create_test_users.py -n 5

Writes straight to MongoDB with the backend's own models (the sign-up API allows 5 accounts a minute and can't make
check-ins in the past). Works on a MongoDB on this machine only.
"""
import argparse
import datetime as dt
import os
import random
import sys
import uuid
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "backend" / "src"
sys.path.insert(0, str(SRC))

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
# The compose stack's local credentials (docker-compose.yml).
MONGO_URI = "mongodb://coresync:local-mongo-app-change-me@localhost:27017/?authSource=admin"
TIMEZONE = "Europe/Madrid"
NAMES = ("Alex", "Maria", "Sam", "Elena", "Tom", "Lucia", "Ivan", "Nora", "Leo", "Anna")

# value: (title, colour, goals); goal: (title, minimum, target, stretch, deadline in days, reached, actions);
# action: (summary, type, repeat rule, weekdays (0 = Monday), hour, minutes, share of days done)
CATALOGUE = (
    ("Health", "#2e7d32", (
        ("Run a 10k", "Run once a week", "Run 5 km without stopping", "Finish a 10k race", 90, "min", (
            ("Morning run", "min", "weekly", [0, 2, 5], 7, 40, .85),
            ("Stretch for 10 minutes", "min", "daily", None, 21, 10, .7))),
        ("Sleep 8 hours", "In bed by midnight", "In bed by 23:00 on weekdays", "8 hours every night", None, None, (
            ("Phone away at 22:30", "mid", "daily", None, 22, 5, .55),)))),
    ("Family", "#c62828", (
        ("More time together", "One dinner together a week", "A family day every weekend", "A two-week holiday", 120, "min", (
            ("Family dinner without phones", "min", "weekly", [4], 19, 90, .9),
            ("Plan the weekend outing", "mid", "weekly", [3], 20, 20, .6))),)),
    ("Career", "#1565c0", (
        ("Get promoted to team lead", "Agree goals with my manager", "Lead one project", "Team lead role", 150, None, (
            ("Deep work block", "mid", "weekly", [0, 1, 2, 3, 4], 9, 90, .75),
            ("1:1 with my manager", "min", "bi-weekly", None, 11, 30, 1))),)),
    ("Learning", "#6a1b9a", (
        ("Speak Spanish at B2", "10 minutes a day", "Hold a 30-minute conversation", "Pass the DELE B2", 200, "min", (
            ("Spanish practice", "min", "daily", None, 18, 15, .8),
            ("Conversation class", "mid", "weekly", [1], 19, 60, .85))),
        ("Read 12 books this year", "1 book a month", "12 books", "20 books", 8, "mid", (
            ("Read 20 pages", "min", "daily", None, 22, 30, .35),)))),
    ("Finances", "#ef6c00", (
        ("Build an emergency fund", "Save 1 month of expenses", "Save 3 months", "Save 6 months", 300, "min", (
            ("Review the budget", "min", "weekly", [6], 17, 30, .8),)),)),
    ("Friendship", "#00838f", (
        ("Stay close to old friends", "One call a week", "Meet someone every week", "A weekend trip together", 60, None, (
            ("Call a friend", "min", "weekly", [2, 6], 18, 30, .7),)),)),
    ("Creativity", "#ad1457", (
        ("Play the guitar again", "Practise twice a week", "Learn 5 songs", "Play for friends", 100, "min", (
            ("Guitar practice", "min", "weekly", [1, 3, 5], 20, 30, .65),)),)),
)


def positive(value):
    number = int(value)
    if not 1 <= number <= 1000:
        raise argparse.ArgumentTypeError("use a number from 1 to 1000")
    return number


def parse(argv):
    parser = argparse.ArgumentParser(description="Create test users with sample data in the local stack.")
    parser.add_argument("-n", "--count", type=positive, default=1, help="how many users (default 1)")
    parser.add_argument("--plan", choices=("free", "premium", "mixed"), default="premium",
                        help="mixed: every second user is on Free (default premium)")
    parser.add_argument("--password", default="123456", help="the same for all of them (default 123456)")
    parser.add_argument("--prefix", default="tester", help="emails are <prefix><number>@<domain> (default tester)")
    parser.add_argument("--domain", default="example.com", help="default example.com")
    parser.add_argument("--weeks", type=int, choices=range(0, 53), default=6, metavar="0-52",
                        help="weeks of past check-ins (default 6)")
    parser.add_argument("--empty", action="store_true", help="no values, goals or actions; login opens the setup wizard")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--reset", action="store_true", help="delete and create again the users that already exist")
    action.add_argument("--delete", action="store_true", help="delete every user this script made, with their data")
    parser.add_argument("--mongo-uri", default=MONGO_URI, help="default: the compose stack; localhost only")
    parser.add_argument("--database", default="coresync")
    return parser.parse_args(argv)


def is_local(uri):
    from pymongo.uri_parser import parse_uri
    return not uri.startswith("mongodb+srv") and all(host in LOCAL_HOSTS for host, _ in parse_uri(uri)["nodelist"])


def occurs(day, start, rule, weekdays):
    if rule == "daily":
        return True
    if weekdays:
        return day.weekday() in weekdays
    return (day - start).days % {"weekly": 7, "bi-weekly": 14}[rule] == 0


def check_ins(rng, action, start, today, hour, done_share, tz):
    from util.time_util import UTC
    logs = []
    for offset in range((today - start).days):                  # up to yesterday: today is left for the tester
        day = start + dt.timedelta(days=offset)
        roll = rng.random()
        if not occurs(day, start, action["repeat_rule"], action.get("weekdays")) or roll >= (1 + done_share) / 2:
            continue                                            # not planned, or no answer that day
        status = "done" if roll < done_share else "skipped"
        at = dt.datetime.combine(day, dt.time(hour, 30), tzinfo=tz).astimezone(UTC).replace(tzinfo=None)
        logs.append({"_id": uuid.uuid4().hex, "user_id": action["user_id"], "action_id": action["_id"],
                     "goal_id": action["goal_id"], "value_id": action["value_id"], "occurrence_date": day.isoformat(),
                     "status": status, "note": None, "created_at": at, "updated_at": at,
                     "reason": rng.choice(["time", "energy", "forgot"]) if status == "skipped" else None})
    return logs


def add_data(db, user_id, rng, weeks, tz, now):
    from db.model.action import Action
    from db.model.goal import Goal
    from db.model.value import Value
    from util import reminder_schedule
    today = dt.datetime.now(tz).date()
    first = today - dt.timedelta(weeks=weeks)
    dates = {"create_date": now - dt.timedelta(weeks=weeks, days=1), "last_modified_date": now}
    found = {"values": [], "goals": [], "actions": [], "action_logs": []}

    def add(collection, model):
        doc = {**model.to_bson(), "_id": model.id}
        found[collection].append(doc)
        return doc

    for position, (title, color, goals) in enumerate(rng.sample(CATALOGUE, rng.randint(3, 5))):
        value = add("values", Value(user_id=user_id, title=title, color=color, custom=True, weight=rng.randint(3, 5),
                                    position=position, **dates))
        for order, (goal_title, low, mid, high, days, reached, actions) in enumerate(goals):
            deadline = dt.datetime.combine(today + dt.timedelta(days=days), dt.time()) if days else None
            goal = add("goals", Goal(user_id=user_id, value_id=value["_id"], title=goal_title, min=low, mid=mid, max=high,
                                     weight=rng.randint(3, 5), deadline=deadline, reached=reached, position=order, **dates))
            for summary, kind, rule, weekdays, hour, minutes, done_share in actions:
                start = first
                while weekdays and start.weekday() not in weekdays:
                    start += dt.timedelta(days=1)
                action = add("actions", Action(
                    user_id=user_id, value_id=value["_id"], goal_id=goal["_id"], summary=summary, type=kind, repeat=True,
                    repeat_rule=rule, weekdays=weekdays, duration_minutes=minutes, notify=False,
                    start_date=dt.datetime.combine(start, dt.time(hour)), **dates))
                found["action_logs"] += check_ins(rng, action, start, today, hour, done_share, tz)
    for collection, docs in found.items():
        if docs:
            db[collection].insert_many(docs)
    reminder_schedule.resync_user(db, user_id, tz)
    return {name: len(docs) for name, docs in found.items()}


def create(db, args, number, email, password_hash):
    from auth.consents import record_signup_consents
    from db.model.user import User
    from rbac.assignments import grant
    from util.profiles import ensure_profile
    from util.reminder_schedule import user_timezone
    from util.time_util import utcnow
    now = utcnow()
    plan = args.plan if args.plan != "mixed" else ("premium" if number % 2 else "free")
    user = User(name=f"{NAMES[(number - 1) % len(NAMES)]} Test {number}", email=email, source="CORESYNC",
                password=password_hash, email_verified=True, timezone=TIMEZONE, agreed_with_terms=True,
                subscribed_to_news=False, date_of_birth=dt.datetime(1990, 1, 1),
                create_date=now - dt.timedelta(weeks=args.weeks, days=8))   # Community asks for 7 days
    doc = {**user.to_bson(), "_id": user.id, "test_user": True}             # the mark --delete and --reset look for
    if not args.empty:
        doc["onboarding"] = {"status": "skipped", "step": 0, "value_ids": [], "goal_ids": [], "updated_at": now,
                             "finished_at": now}
    db.users.insert_one(doc)
    record_signup_consents(user.id, False, db=db)
    ensure_profile(db, doc)
    if plan == "premium":
        grant(db, user.id, "premium", granted_by="cli:create_test_users", note="local test user")
    counts = {} if args.empty else add_data(db, user.id, random.Random(number), args.weeks, user_timezone(doc), now)
    return plan, counts


def delete(db, query):
    from util.account_deletion import erase_user_data
    users = list(db.users.find({**query, "test_user": True}, {"_id": 1}))
    for user in users:
        db.users.delete_one({"_id": user["_id"]})
        erase_user_data(db, user["_id"], None)
    return len(users)


def run(db, args):
    from util.passwords import hash_password
    if args.delete:
        print(f"Deleted {delete(db, {})} test user(s).")
        return 0
    if args.plan != "free" and not db.roles.find_one({"_id": "premium"}):
        print("The plans aren't in the database yet: start the stack first (it runs the migrations).", file=sys.stderr)
        return 1
    password_hash = hash_password(args.password)
    print(f"Password for all: {args.password}")
    for number in range(1, args.count + 1):
        email = f"{args.prefix}{number}@{args.domain}".lower()
        if args.reset:
            delete(db, {"email": email})
        if db.users.find_one({"email": email}):
            print(f"  {email}: exists, left as it is")
            continue
        plan, counts = create(db, args, number, email, password_hash)
        print(f"  {email}: {plan}" + "".join(f", {count} {name.replace('action_logs', 'check-ins')}"
                                              for name, count in counts.items()))
    return 0


def main(argv=None):
    args = parse(argv)
    if not is_local(args.mongo_uri):
        print("Refusing: this makes accounts with a known password, so only a MongoDB on localhost is allowed.",
              file=sys.stderr)
        return 2
    # The arguments decide where to write, whatever backend/.env or the shell says.
    os.environ.update(MONGO_URI=args.mongo_uri, DATABASE_NAME=args.database, STORAGE_BACKEND="gridfs", DEV_MODE="true")
    from flask import Flask

    from config import load_config
    from db.connection import get_db
    app = Flask("create_test_users")
    app.config.update(load_config())
    with app.app_context():
        return run(get_db(), args)


if __name__ == "__main__":
    sys.exit(main())
