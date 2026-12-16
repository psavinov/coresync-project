"""Rhythm (RP-03): heatmap days, weekdays, per value, best / most missed action, periods, streak; ACTION_NEVER_DONE."""
import datetime as dt

from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc
from report import insights, rhythm, rules

TODAY = dt.date(2026, 6, 28)          # a Sunday


def daily(_id, value_id="v1", goal_id="g1", start=dt.datetime(2026, 1, 1, 8), rule="daily", **kw):
    return {"_id": _id, "goal_id": goal_id, "value_id": value_id, "summary": _id.title(), "repeat": True,
            "repeat_rule": rule, "start_date": start, "end_date": None, **kw}


def logs(action_id, days_ago, status="done"):
    return [{"action_id": action_id, "occurrence_date": (TODAY - dt.timedelta(days=d)).isoformat(), "status": status}
            for d in days_ago]


def test_days_weekdays_and_periods():
    acts = [daily("run")]
    # done every day except Fridays (skipped) and the last 3 days (missed)
    marks = [d for d in range(3, 84) if (TODAY - dt.timedelta(days=d)).weekday() != 4]
    fridays = [d for d in range(3, 84) if (TODAY - dt.timedelta(days=d)).weekday() == 4]
    r = rhythm.build(acts, logs("run", marks) + logs("run", fridays, "skipped"), TODAY)
    assert r["from"] == "2026-04-06" and r["to"] == "2026-06-28" and len(r["days"]["expected"]) == 84
    assert r["days"]["expected"] == [1] * 84
    assert sum(r["days"]["done"]) == len(marks) and sum(r["days"]["skipped"]) == len(fridays)
    assert r["days"]["done"][-3:] == [0, 0, 0]
    assert r["weak_weekday"] == 4 and r["best_weekday"] is not None and r["best_weekday"] != 4
    assert r["by_weekday"][4] == {"expected": 12, "done": 0}
    assert r["periods"]["days"] == 28 and r["periods"]["recent"]["expected"] == 28 and r["periods"]["before"]["expected"] == 28
    assert r["streak"] == 0                              # nothing done today or yesterday


def test_actions_created_mid_window_count_from_their_start_and_weekdays_need_three_weeks():
    acts = [daily("new", start=dt.datetime(2026, 6, 15, 8))]
    r = rhythm.build(acts, logs("new", range(0, 14)), TODAY)
    assert sum(r["days"]["expected"]) == 14 and r["days"]["expected"][:70] == [0] * 70
    assert r["best_weekday"] is None and r["weak_weekday"] is None        # only 2 weeks of plan
    assert r["streak"] == 14


def test_per_value_follow_through_and_weekly_bars():
    acts = [daily("run", "v1"), daily("call", "v2", goal_id="g2", rule="weekly")]
    r = rhythm.build(acts, logs("run", range(0, 28, 2)) + logs("call", [3]), TODAY)
    assert r["by_value"]["v1"]["expected"] == 28 and r["by_value"]["v1"]["done"] == 14
    v2 = r["by_value"]["v2"]
    assert v2["expected"] == 4 and v2["done"] == 1
    assert len(v2["weekly"]) == rules.VALUE_SPARK_WEEKS and v2["weekly"][-1] == [1, 1]   # Thursday 3 days ago
    assert all(exp == 1 for _, exp in v2["weekly"])                      # [done, expected] per week


def test_best_and_most_missed_action_need_enough_occurrences():
    acts = [daily("run"), daily("read"), daily("rare", rule="weekly")]
    r = rhythm.build(acts, logs("run", range(28)) + logs("read", range(0, 28, 7)), TODAY)
    assert r["top_action"]["action_id"] == "run" and r["top_action"]["done"] == 28 and r["top_action"]["title"] == "Run"
    assert r["weak_action"]["action_id"] == "rare"                       # 4 expected, 0 done
    one = rhythm.build([daily("run")], logs("run", range(28)), TODAY)
    assert one["top_action"]["action_id"] == "run" and one["weak_action"] is None
    none = rhythm.build([], [], TODAY)
    assert none["top_action"] is None and none["weak_action"] is None and none["periods"]["recent"]["rate"] is None


def test_streak_counts_from_yesterday_when_today_is_empty():
    assert rhythm.streak(logs("a", [1, 2, 3, 5]), TODAY) == 3
    assert rhythm.streak(logs("a", [0, 1]) + logs("b", [2], "skipped"), TODAY) == 2
    assert rhythm.streak([], TODAY) == 0


def test_never_done_insight_and_dismissal():
    values = [value_doc(_id="v1", weight=5)]
    goals = [goal_doc(_id="g1", value_id="v1")]
    acts = [daily("run"), daily("swim", rule="weekly"), daily("yoga", start=dt.datetime(2026, 6, 26, 8))]
    found = insights.build(values, goals, acts, logs("swim", [3]), TODAY)          # swim: Thursdays, done once
    never = next(i for i in found["problems"] if i["code"] == "ACTION_NEVER_DONE")
    assert never["entity_ids"] == ["run"] and never["severity"] == 2 and never["priority"] == 10   # yoga: only 3 expected
    assert never["params"] == {"count": 1, "first": {"action_id": "run", "goal_id": "g1", "value_id": "v1",
                                                     "title": "Run", "expected": 28}, "days": 28}
    two = insights.build(values, goals, acts + [daily("walk")], logs("swim", [3]), TODAY)
    both = next(i for i in two["problems"] if i["code"] == "ACTION_NEVER_DONE")
    assert both["params"]["count"] == 2 and both["params"]["first"]["action_id"] == "run"
    one_left = insights.without_dismissed(two, {("ACTION_NEVER_DONE", "run")})
    left = next(i for i in one_left["problems"] if i["code"] == "ACTION_NEVER_DONE")
    assert left["entity_ids"] == ["walk"] and left["params"] == {"count": 1, "days": 28}          # the named one was hidden
    hidden = insights.without_dismissed(found, {("ACTION_NEVER_DONE", "run")})
    assert not any(i["code"] == "ACTION_NEVER_DONE" for i in hidden["problems"])
    achieved = insights.build(values, [goal_doc(_id="g1", value_id="v1", achieved=True)], acts, [], TODAY)
    assert not any(i["code"] == "ACTION_NEVER_DONE" for i in achieved["problems"])     # achieved goal: no nagging


@freeze_time("2026-06-28 12:00:00")
def test_report_includes_rhythm_from_84_days(client, db, headers):
    db.values.insert_one(value_doc(_id="v1", weight=5))
    db.goals.insert_one(goal_doc(_id="g1", value_id="v1"))
    db.actions.insert_one(action_doc(_id="a1", repeat=True, repeat_rule="daily", start_date=dt.datetime(2026, 1, 1, 8),
                                     end_date=None))
    db.action_logs.insert_many([{"_id": f"l{d}", "user_id": "u1", "action_id": "a1",
                                 "occurrence_date": (TODAY - dt.timedelta(days=d)).isoformat(), "status": "done"}
                                for d in (1, 60, 80)])
    r = body(client.get("/users/u1/report", headers=headers))["rhythm"]
    assert sum(r["days"]["done"]) == 3 and r["streak"] == 1                 # 60 and 80 days ago count too
    assert set(r) == {"from", "to", "days", "by_weekday", "best_weekday", "weak_weekday", "by_value", "top_action",
                      "weak_action", "periods", "streak"}
