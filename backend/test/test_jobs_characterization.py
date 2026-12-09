"""Characterization net for background jobs (Simplification CS-02).

1. The job catalogue: every registered actor's queue, retries and time limit, and the periodic schedule.
2. The scheduled pipelines on one seeded database with a frozen clock: schedule sync → dispatch → per-user jobs →
   emails, inbox items, reports and the next run times they leave behind.

Both are compared with `test/snapshots/jobs/*.json`. A refactor of `jobs/`, `notifications/` or `report/` must leave
them unchanged; `UPDATE_SNAPSHOTS=1` rewrites them (only after the diff was reviewed as non-functional).
"""
import datetime as dt
import json
import os
import re

import pytest
from freezegun import freeze_time

from conftest import default_role, insert_user
from helpers import action_doc

SNAPSHOTS = os.path.join(os.path.dirname(__file__), "snapshots", "jobs")


def check_snapshot(name, data):
    path = os.path.join(SNAPSHOTS, f"{name}.json")
    text = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    if os.environ.get("UPDATE_SNAPSHOTS") or not os.path.exists(path):
        os.makedirs(SNAPSHOTS, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    with open(path, encoding="utf-8") as f:
        assert json.loads(f.read()) == json.loads(text), f"{name} changed: rerun with UPDATE_SNAPSHOTS=1 only if intended"


def test_job_catalogue_and_periodic_schedule():
    import jobs.registry  # noqa: F401  (registers every actor)
    from jobs import runtime, scheduler
    actors = {}
    for name in sorted(runtime.broker.get_declared_actors()):
        actor = runtime.broker.get_actor(name)
        module = getattr(actor.fn, "__module__", "") or ""
        if not module.startswith(("jobs", "email_delivery", "notifications", "report", "ai")):
            continue                                    # actors declared by test modules
        actors[name] = {"queue": actor.queue_name,
                        **{k: actor.options[k] for k in sorted(actor.options)
                           if k in ("max_retries", "time_limit", "min_backoff", "max_backoff")}}
    periodic = [[actor.actor_name, cron] for actor, cron in scheduler.PERIODIC_JOBS]
    check_snapshot("catalogue", {"actors": actors, "periodic": periodic})


# --- pipelines on a seeded database -------------------------------------------------------------------------------

SUNDAY_1800_MADRID = "2026-05-17 16:00:00"     # CEST: weekly reports and weekly digests fall due
MONDAY_0800_MADRID = "2026-05-18 06:00:00"     # daily digest, morning summary at 08:00


@pytest.fixture
def seeded(app, db, outbox):
    from notifications import preferences
    from notifications.service import notify
    from util.pubsub import InProcessPubSub, set_pubsub
    set_pubsub(app, InProcessPubSub())
    default_role(db, "premium")                  # weekly reports are a paid feature (I-07.14)
    people = [("u1", "ann@example.com", "Ann", "Europe/Madrid", "en"),
              ("u2", "boris@example.com", "Boris", "Europe/Moscow", "ru"),
              ("u3", "carla@example.com", "Carla", "America/Mexico_City", "es")]
    for uid, email, name, tz, lang in people:
        insert_user(db, user_id=uid, email=email, name=name, timezone=tz, language=lang, email_verified=True)
    db.values.insert_many([{"_id": f"v-{uid}", "user_id": uid, "name": "Health", "weight": 5,
                            "create_date": dt.datetime(2026, 5, 1), "last_modified_date": dt.datetime(2026, 5, 1)}
                           for uid, *_ in people])
    db.actions.insert_many([action_doc(user_id=uid, _id=f"a-{uid}", value_id=f"v-{uid}", repeat=True, repeat_rule="daily",
                                       start_date=dt.datetime(2026, 5, 1, 9), end_date=None)
                            for uid, *_ in people])
    for uid, *_ in people:                       # active this week, so the weekly report is written
        db.sessions.insert_one({"_id": f"s-{uid}", "user_id": uid, "last_used_at": dt.datetime(2026, 5, 15, 12),
                                "expires_at": dt.datetime(2026, 6, 15)})
        db.action_logs.insert_one({"_id": f"l-{uid}", "user_id": uid, "action_id": f"a-{uid}", "goal_id": "g1",
                                   "value_id": f"v-{uid}", "occurrence_date": "2026-05-14", "status": "done"})
    with app.app_context():
        preferences.update(db, "u1", {"types": {"reminder.due": {"email": "daily"}, "report.ready": {"email": "weekly"}},
                                      "morning_summary": "08:00"})
        preferences.update(db, "u2", {"types": {"reminder.due": {"email": "weekly"}}})
        with freeze_time("2026-05-16 09:00:00"):          # pending items for the digests
            for uid in ("u1", "u2", "u3"):
                for summary in ("Call mom", "Gym"):
                    notify(uid, "reminder.due", "REMINDER_DUE", {"summary": summary}, db=db)
        yield db, outbox
    set_pubsub(app, None)


def _capture_enqueue(monkeypatch):
    import jobs
    sent = []

    def fake_enqueue(actor, *args, idempotency_key=None, **kwargs):
        sent.append({"actor": actor.actor_name, "args": list(args), "idempotency_key": idempotency_key})
        return actor
    monkeypatch.setattr(jobs, "enqueue", fake_enqueue)
    return sent


def _state(db, outbox):
    return {
        "schedules": sorted([{"kind": r["kind"], "user_id": r["user_id"], "next_run_at": r["next_run_at"],
                              "tz": r.get("tz")} for r in db.schedules.find()],
                            key=lambda r: (r["kind"], r["user_id"])),
        "emails": [{"to": m["To"], "subject": m["Subject"]} for m in outbox],
        "inbox": sorted([[n["user_id"], n["type"], (n.get("i18n") or {}).get("code")] for n in db.notifications.find()]),
        "reports": sorted([[r["user_id"], r.get("kind"), r.get("period", {}).get("start") if isinstance(r.get("period"), dict)
                            else r.get("week")] for r in db.reports.find()], key=str),
    }


def _run(sent, start=0):
    """Run the per-user jobs the dispatchers enqueued (their bodies, without a broker); returns their results."""
    from jobs import runtime
    results = []
    for msg in sent[start:]:
        result = runtime.broker.get_actor(msg["actor"]).fn(*msg["args"])
        if isinstance(result, str) and re.fullmatch(r"[0-9a-f]{24}|[0-9A-HJKMNP-TV-Z]{26}", result):
            result = "<new id>"                          # an ObjectId or ULID: random per run
        results.append([msg["actor"], msg["args"][0], result if isinstance(result, (str, int, type(None))) else
                        sorted(result) if isinstance(result, dict) else type(result).__name__])
    return results


def test_scheduled_pipelines_on_a_seeded_database(seeded, monkeypatch):
    from jobs import digests, weekly_reports
    db, outbox = seeded
    sent = _capture_enqueue(monkeypatch)
    steps = {}
    with freeze_time("2026-05-17 00:30:00"):
        steps["sync"] = {"weekly_reports_added": weekly_reports.sync_weekly_report_schedules.fn(),
                         "digests": digests.sync_digest_schedules.fn(),
                         "morning_added": digests.sync_morning_summary_schedules.fn()}
        steps["after_sync"] = _state(db, outbox)
    with freeze_time("2026-05-16 09:05:00"):
        from jobs import delivery
        steps["routed"] = delivery.route_notifications.fn()
        steps["after_routing"] = _state(db, outbox)
    with freeze_time(SUNDAY_1800_MADRID):
        steps["sunday_dispatch"] = {"weekly_reports": weekly_reports.dispatch_weekly_reports.fn(),
                                    "digests": digests.dispatch_digests.fn(),
                                    "morning": digests.dispatch_morning_summaries.fn()}
        steps["sunday_enqueued"] = list(sent)
        steps["sunday_results"] = _run(sent)
        steps["after_sunday"] = _state(db, outbox)
    mark = len(sent)
    with freeze_time(MONDAY_0800_MADRID):
        steps["monday_dispatch"] = {"weekly_reports": weekly_reports.dispatch_weekly_reports.fn(),
                                    "digests": digests.dispatch_digests.fn(),
                                    "morning": digests.dispatch_morning_summaries.fn()}
        steps["monday_enqueued"] = sent[mark:]
        steps["monday_results"] = _run(sent, mark)
        steps["after_monday"] = _state(db, outbox)
    check_snapshot("pipelines", steps)


def test_retention_jobs_on_a_seeded_database(seeded):
    from jobs import report_retention, retention
    db, outbox = seeded
    db.users.update_one({"_id": "u1"}, {"$set": {"last_active_at": dt.datetime(2028, 5, 1)}})        # active
    db.users.update_one({"_id": "u2"}, {"$set": {"last_active_at": dt.datetime(2026, 9, 1)}})        # 21 months: warned
    db.users.update_one({"_id": "u3"}, {"$set": {"last_active_at": dt.datetime(2026, 5, 1),          # 25 months, warned
                                                 "retention_warned_at": dt.datetime(2028, 4, 1)}})  # 2 months ago: deleted
    with freeze_time("2028-06-01 04:00:00"):
        results = {"retention": retention.apply_retention.fn(),
                   "report_retention": report_retention.apply_report_retention.fn()}
        check_snapshot("retention", {"results": results, "state": _state(db, outbox),
                                     "users": sorted(u["_id"] for u in db.users.find())})
