"""metrics_daily aggregation on synthetic events (I-14.06)."""
import datetime
import uuid

from analytics import metrics
from analytics.tracking import SALTS_COLLECTION, actor_for

D0 = datetime.date(2026, 11, 2)
T0 = datetime.datetime(2026, 11, 2, 9, 0)
H = datetime.timedelta(hours=1)
DAY = datetime.timedelta(days=1)


def ev(db, name, actor, ts, **props):
    db.events.insert_one({"_id": uuid.uuid4().hex, "name": name, "actor": actor, "ts": ts, "props": props})


def seed(db):
    """Three sign-ups on D0: A activates and keeps coming back, B does a little, C has no consent (no actor)."""
    ev(db, "user_signed_up", "u:a", T0, method="password")
    ev(db, "user_signed_up", "u:b", T0 + 2 * H, method="google")
    ev(db, "user_signed_up", None, T0 + 3 * H, method="password")
    ev(db, "email_verified", "u:a", T0 + H)
    for i in range(3):
        ev(db, "value_created", "u:a", T0 + (2 + i) * H)
    ev(db, "goal_created", "u:a", T0 + 6 * H)
    ev(db, "action_created", "u:a", T0 + 7 * H)
    ev(db, "value_created", "u:b", T0 + 3 * H)
    ev(db, "goal_created", "u:b", T0 + 2 * DAY)                    # too late for activation
    ev(db, "check_in_recorded", "u:a", T0 + DAY, status="done")    # D1
    ev(db, "check_in_recorded", "u:a", T0 + 3 * DAY, status="skipped")
    ev(db, "report_viewed", "u:a", T0 + 7 * DAY, section="summary")  # D7
    ev(db, "check_in_recorded", "u:b", T0 + 30 * DAY, status="done")  # D30
    ev(db, "suggestion_shown", "a:anon1", T0, kind="goal", template_id="health.run-10k")
    ev(db, "subscription_started", "u:a", T0 + 8 * H, plan="premium", interval="month", trial=True)


def day(db, d):
    return db.metrics_daily.find_one({"_id": d.isoformat()})


def test_cohort_activation_retention_and_funnel(db):
    seed(db)
    now = T0 + 40 * DAY
    assert metrics.aggregate(db, D0, D0 + 3 * DAY, now) == 4
    m = day(db, D0)
    assert m["complete"] and m["signups"] == 3 and m["signups_by_method"] == {"google": 1, "password": 2}
    assert m["cohort"]["size"] == 2 and m["cohort"]["activated_24h"] == 1 and m["cohort"]["activation_rate"] == 0.5
    assert m["cohort"]["retained"] == {"d1": 1, "d7": 1, "d30": 1}
    assert m["cohort"]["funnel_7d"] == {"user_signed_up": 2, "email_verified": 1, "value_created": 2,
                                        "goal_created": 2, "action_created": 1, "check_in_done": 1}
    assert m["active"]["dau"] == 2 and m["events"]["suggestion_shown"] == 1   # anonymous isn't a user
    assert m["revenue"] == {"subscriptions_started": 1, "trials_started": 1, "subscriptions_canceled": 0}


def test_rolling_windows_and_north_star(db):
    seed(db)
    metrics.aggregate(db, D0, D0 + 3 * DAY, T0 + 40 * DAY)
    m = day(db, D0 + 3 * DAY)
    assert m["north_star"]["follow_through_users_7d"] == 1
    assert m["active"] == {"dau": 1, "wau": 2, "mau": 2}
    assert m["engagement"]["check_ins_7d"] == 2 and m["engagement"]["check_ins_per_wau"] == 1.0
    assert m["outcome"]["follow_through_rate_7d"] == 0.5


def test_unfinished_days_leave_retention_and_funnel_open(db):
    seed(db)
    metrics.aggregate(db, D0, D0, T0 + 3 * DAY)
    m = day(db, D0)
    assert m["cohort"]["retained"] == {"d1": 1, "d7": None, "d30": None}
    assert m["cohort"]["retention_rate"]["d7"] is None and m["cohort"]["funnel_7d"] is None


def test_recompute_is_reproducible_from_raw_events(db):
    seed(db)
    now = T0 + 40 * DAY
    metrics.aggregate(db, D0, D0 + 3 * DAY, now)
    first = list(db.metrics_daily.find({}, {"computed_at": 0}).sort("_id"))
    db.metrics_daily.update_one({"_id": D0.isoformat()}, {"$set": {"signups": 999}})
    metrics.aggregate(db, D0, D0 + 3 * DAY, now)
    assert list(db.metrics_daily.find({}, {"computed_at": 0}).sort("_id")) == first


def test_a_salt_rotation_does_not_split_a_consenting_user(db):
    db.users.insert_one({"_id": "u1", "analytics_consent": True})
    db[SALTS_COLLECTION].insert_many([{"_id": "p90-3", "secret": "old"}, {"_id": "p90-4", "secret": "new"}])
    old, new = actor_for("u1", "old"), actor_for("u1", "new")
    ev(db, "user_signed_up", old, T0, method="password")
    ev(db, "check_in_recorded", new, T0 + 7 * DAY, status="done")    # after the rotation
    metrics.aggregate(db, D0, D0, T0 + 40 * DAY)
    assert day(db, D0)["cohort"]["retained"]["d7"] == 1


def test_jobs_cover_the_backfill_window_and_today(db):
    now = datetime.datetime(2026, 12, 3, 1, 10)
    assert metrics.aggregate_recent(db, now) == metrics.BACKFILL_DAYS
    assert day(db, datetime.date(2026, 12, 2)) and day(db, datetime.date(2026, 12, 2) - 31 * DAY)
    assert metrics.aggregate_today(db, now) == 1 and not day(db, datetime.date(2026, 12, 3))["complete"]


def test_jobs_are_scheduled():
    from jobs.analytics import aggregate_metrics_daily, aggregate_metrics_today
    from jobs.scheduler import PERIODIC_JOBS
    assert (aggregate_metrics_daily, {"hour": 1, "minute": 10}) in PERIODIC_JOBS
    assert (aggregate_metrics_today, {"minute": 5}) in PERIODIC_JOBS
