"""Slip risk (I-16.14): `ai/risk.py`, the `slip_risk` use case, its endpoint and the weekly priors job."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from ai import risk
from conftest import auth, default_role, insert_user
from util.time_util import local_now

MADRID = ZoneInfo("Europe/Madrid")
TODAY = dt.date(2026, 12, 9)                         # a Wednesday
URL = "/api/v1/users/u1/ai/slip-risk"


def _daily(aid="run", days_ago=40, **extra):
    return {"_id": aid, "repeat": True, "repeat_rule": "daily",
            "start_date": dt.datetime.combine(TODAY - dt.timedelta(days=days_ago), dt.time(7, 0)), **extra}


def _logs(aid, statuses, today=TODAY):
    """statuses[i] is the check-in of `today - (i + 1)` days: "done", "skipped" or None (missed)."""
    return [{"action_id": aid, "occurrence_date": (today - dt.timedelta(days=i + 1)).isoformat(), "status": s}
            for i, s in enumerate(statuses) if s]


def test_chance_follows_the_prior_without_history_and_recent_days_weigh_more():
    p, past = risk.chance(_daily(days_ago=0), {}, TODAY, 0.6)
    assert p == pytest.approx(0.6) and past["expected"] == 0
    recent_good = risk._statuses(_logs("run", ["done"] * 10 + [None] * 20))
    recent_bad = risk._statuses(_logs("run", [None] * 20 + ["done"] * 10))
    good, _ = risk.chance(_daily(days_ago=30), recent_good, TODAY, 0.6)
    bad, _ = risk.chance(_daily(days_ago=30), recent_bad, TODAY, 0.6)
    assert good > bad                                           # same counts, different recency
    skipped = risk._statuses(_logs("run", ["skipped"] * 30))
    assert risk.chance(_daily(), skipped, TODAY, 0.6)[0] < 0.1  # skipping counts as not done


def test_at_risk_needs_history_an_upcoming_occurrence_and_a_low_chance():
    actions = [_daily("bad"), _daily("good"), _daily("new", days_ago=2),
               {**_daily("over"), "end_date": dt.datetime.combine(TODAY - dt.timedelta(days=1), dt.time(8, 0))}]
    logs = _logs("bad", [None] * 30) + _logs("good", ["done"] * 30) + _logs("over", [None] * 30)
    found = risk.at_risk(actions, logs, TODAY)
    assert [r["action_id"] for r in found] == ["bad"]           # new: < 3 past; over: not due again
    assert found[0]["next"] == TODAY and found[0]["expected"] == 40
    checked = logs + [{"action_id": "bad", "occurrence_date": TODAY.isoformat(), "status": "done"}]
    assert risk.at_risk(actions, checked, TODAY)[0]["next"] == TODAY + dt.timedelta(days=1)   # today's is done


def test_back_test_beats_the_last_four_weeks_baseline_and_is_calibrated():
    from ai.evals import slip_risk_backtest
    result = slip_risk_backtest.backtest(users=40, seed=3)
    assert result["brier_model"] <= result["brier_baseline"]
    for bucket in ("0.2–0.3", "0.3–0.4"):
        count, observed = result["calibration"][bucket]
        low = float(bucket.split("–")[0])
        assert count and abs(observed - (low + 0.05)) <= 0.1


def test_priors_job_stores_rates_per_rule_without_user_ids(db):
    for n in range(3):
        uid = f"p{n}"
        db.actions.insert_one({**_daily(f"{uid}-run"), "user_id": uid})
        db.action_logs.insert_many([{**log, "user_id": uid} for log in _logs(f"{uid}-run", ["done", None] * 20)])
    doc = risk.refresh_priors(db, today=TODAY)
    stored = db.ai_priors.find_one({"_id": "slip_risk"})
    assert stored["rates"] == {"daily": pytest.approx(0.5, abs=0.05)} and stored["users"] == 3
    assert "p0" not in str(stored) and doc["counts"]["weekly"] == {"done": 0, "expected": 0}
    four = [_daily(days_ago=4)]
    logs = _logs("run", [None, None, None, "done"])
    assert risk.at_risk(four, logs, TODAY, {"rates": {"daily": 0.0}})                 # the prior is used …
    assert risk.at_risk(four, logs, TODAY, {"rates": {"daily": 1.0}}) == []           # … and moves the chance


# --- endpoint -----------------------------------------------------------------------------------------------------

@pytest.fixture
def runner(db):
    """A daily run missed most of the last weeks; today's is done, so nothing slipped this week."""
    user = insert_user(db, timezone="Europe/Madrid", ai_opt_in=True, language="en")
    today = local_now(MADRID).date()
    db.values.insert_many([{"_id": "val", "user_id": "u1", "title": "Health", "weight": 4},
                           {"_id": "val2", "user_id": "u1", "title": "Family", "weight": 2}])
    db.goals.insert_many([{"_id": "goal", "user_id": "u1", "value_id": "val", "title": "Run 10 km", "weight": 3},
                          {"_id": "goal2", "user_id": "u1", "value_id": "val2", "title": "Dinners", "weight": 3}])
    start = dt.datetime.combine(today - dt.timedelta(days=50), dt.time(0, 0))
    db.actions.insert_many([
        {"_id": "run", "user_id": "u1", "goal_id": "goal", "value_id": "val", "type": "min", "summary": "Evening run",
         "repeat": True, "repeat_rule": "daily", "start_date": start, "version": 1},
        {"_id": "call", "user_id": "u1", "goal_id": "goal2", "value_id": "val2", "type": "min", "summary": "Call mom",
         "repeat": True, "repeat_rule": "daily", "start_date": start, "version": 1}])
    statuses = ["done"] * 6 + [None] * 44                    # done this week, missed before
    db.action_logs.insert_many([{**log, "user_id": "u1"} for log in _logs("run", statuses, today)]
                               + [{"user_id": "u1", "action_id": "run", "occurrence_date": today.isoformat(),
                                   "status": "done"}]
                               + [{**log, "user_id": "u1"} for log in _logs("call", ["done"] * 50, today)]
                               + [{"user_id": "u1", "action_id": "call", "occurrence_date": today.isoformat(),
                                   "status": "done"}])
    default_role(db, "advanced")
    return user


def test_advanced_gets_the_risky_action_with_one_remedy(client, db, runner):
    resp = client.get(URL, headers=auth("u1"))
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["use_case"] == "slip_risk" and data["kind"] == "draft"
    [item] = data["output"]["items"]
    assert item["action_id"] == "run" and 0 <= item["chance_pct"] < 40
    assert item["remedy"] in ("pause", "smaller") and item["to_time"] is None
    assert "Evening run" in item["text"] and "tomorrow" in item["text"]
    assert data["actions"]["run"]["goal_id"] == "goal"


def test_not_now_and_gates(client, db, runner):
    path = "/api/v1/users/u1/ai/drafts/slip_risk/run/dismiss"
    assert client.put(path, headers=auth("u1")).status_code == 200
    assert client.get(URL, headers=auth("u1")).get_json()["output"]["items"] == []
    assert client.delete(path, headers=auth("u1")).status_code == 200
    assert len(client.get(URL, headers=auth("u1")).get_json()["output"]["items"]) == 1
    default_role(db, "free")
    assert client.get(URL, headers=auth("u1")).get_json()["code"] == "FEATURE_NOT_AVAILABLE"


def test_weekly_summary_keeps_an_eye_on_the_risky_action(client, db, runner):
    from ai import service
    with client.application.app_context():
        out = service.generate(db, runner, "weekly_summary", today=local_now(MADRID).date())["output"]
    assert out["slipped"] is None
    assert out["suggestion"].startswith("Keep an eye on “Evening run” next week")


def test_scheduled_weekly(db):
    from jobs.scheduler import PERIODIC_JOBS
    assert any(actor.actor_name == "refresh_slip_risk_priors" and spec.get("day_of_week") == "mon"
               for actor, spec in PERIODIC_JOBS)


def test_demo_seed_risk_scenario(client, db):
    from scripts import seed_coaching_demo as demo
    insert_user(db, email="premium@coresync.me", timezone="Europe/Madrid")
    default_role(db, "premium")
    assert demo.main(["--email", "premium@coresync.me", "--scenario", "risk"], db=db, out=lambda _: None,
                     config={"dev_mode": True}) == 0
    [item] = client.get(URL, headers=auth("u1")).get_json()["output"]["items"]
    assert item["remedy"] in ("pause", "smaller") and "Coaching demo · Read 20 pages" in item["text"]


def test_pause_score_is_the_what_if_simulation(client, db, runner):
    from ai import context as ctx
    from report import store, whatif
    today = local_now(MADRID).date()
    with client.application.app_context():
        data = ctx.build(db, runner, today, "slip_risk")
    [(ref, r)] = data.data["risk"].items()
    base = whatif.Base(*store.load_inputs(db, "u1", today, days=7 * 12), today)
    assert r["alignment"] == base.current["alignment"]
    assert r["alignment_if_paused"] == base.simulate([{"type": "pause_action", "action_id": "run"}])["alignment"]
