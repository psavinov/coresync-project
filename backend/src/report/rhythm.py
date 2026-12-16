"""Rhythm (RP-03): when check-ins happen, from the same inputs as the engine. Pure functions, local calendar days.

    days         per day of the last RHYTHM_WEEKS weeks: expected, done and skipped occurrences (three lists)
    by_weekday   expected / done per weekday (0 = Monday), with the best and weakest named once there are enough weeks
    by_value     per value: expected / done / skipped over the follow-through window, and done ÷ expected per week
    actions      the most reliable and the most missed action (≥ MIN_OCCURRENCES_FOR_RANKING expected)
    periods      follow-through of the last window and the one before it
    streak       days in a row up to today (or yesterday) with at least one done check-in

Codes and numbers only; the frontend writes the sentences.
"""
import datetime as dt

from report import rules
from report.occurrences import _day, occurrences

WEEK = 7


def _counts(actions, logs, start, end):
    """{(action_id, day): status} and per action the sorted expected days in [start, end]."""
    status = {(log["action_id"], _day(log["occurrence_date"])): log.get("status") for log in logs}
    expected = {a["_id"]: occurrences(a, start, end) for a in actions}
    return status, expected


def _rate(done, expected):
    return round(done / expected, 4) if expected else None


def _window(status, expected, start, end):
    """expected / done / skipped per action between start and end (inclusive)."""
    out = {}
    for aid, days in expected.items():
        inside = [d for d in days if start <= d <= end]
        marks = [status.get((aid, d)) for d in inside]
        out[aid] = {"expected": len(inside), "done": marks.count("done"), "skipped": marks.count("skipped")}
    return out


def build(actions, logs, today, weeks=rules.RHYTHM_WEEKS):
    start = today - dt.timedelta(days=WEEK * weeks - 1)
    status, expected = _counts(actions, logs, start, today)
    width = (today - start).days + 1

    exp_day, done_day, skip_day = [0] * width, [0] * width, [0] * width
    for aid, days in expected.items():
        for d in days:
            i = (d - start).days
            exp_day[i] += 1
            mark = status.get((aid, d))
            done_day[i] += mark == "done"
            skip_day[i] += mark == "skipped"

    by_weekday = [{"expected": 0, "done": 0} for _ in range(WEEK)]
    for i in range(width):
        wd = (start + dt.timedelta(days=i)).weekday()
        by_weekday[wd]["expected"] += exp_day[i]
        by_weekday[wd]["done"] += done_day[i]
    planned_days = [i for i in range(width) if exp_day[i]]
    weeks_with_plan = ((width - planned_days[0]) // WEEK) if planned_days else 0
    ranked = [(wd, c) for wd, c in enumerate(by_weekday) if c["expected"] >= rules.MIN_OCCURRENCES_FOR_RANKING]
    best = weak = None
    if weeks_with_plan >= rules.RHYTHM_MIN_WEEKS and len(ranked) > 1:
        rate = {wd: c["done"] / c["expected"] for wd, c in ranked}
        by_rate = sorted(rate, key=lambda wd: (rate[wd], -wd))
        if rate[by_rate[0]] != rate[by_rate[-1]]:         # all weekdays alike: nothing to name
            weak, best = by_rate[0], by_rate[-1]

    window = rules.FOLLOW_THROUGH_WINDOW_DAYS
    recent_start = today - dt.timedelta(days=window - 1)
    recent = _window(status, expected, recent_start, today)
    before = _window(status, expected, recent_start - dt.timedelta(days=window), recent_start - dt.timedelta(days=1))

    by_value = {}
    spark_start = today - dt.timedelta(days=WEEK * rules.VALUE_SPARK_WEEKS - 1)
    for action in actions:
        vid = action.get("value_id")
        row = by_value.setdefault(vid, {"expected": 0, "done": 0, "skipped": 0,
                                        "weekly": [[0, 0] for _ in range(rules.VALUE_SPARK_WEEKS)]})
        for key in ("expected", "done", "skipped"):
            row[key] += recent[action["_id"]][key]
        for d in expected[action["_id"]]:
            if d >= spark_start:
                week = (d - spark_start).days // WEEK
                row["weekly"][week][0] += 1
                row["weekly"][week][1] += status.get((action["_id"], d)) == "done"
    for row in by_value.values():          # [done, expected] per week, oldest first; [0, 0] = nothing planned
        row["weekly"] = [[done, exp] for exp, done in row["weekly"]]

    ranked_actions = [(aid, c) for aid, c in recent.items() if c["expected"] >= rules.MIN_OCCURRENCES_FOR_RANKING]
    titles = {a["_id"]: a.get("summary") for a in actions}

    def named(aid, c):
        return {"action_id": aid, "title": titles.get(aid), **c} if aid else None

    top = max(ranked_actions, key=lambda x: (x[1]["done"] / x[1]["expected"], x[1]["expected"], x[0]), default=(None, None))
    weak_a = min(ranked_actions, key=lambda x: (x[1]["done"] / x[1]["expected"], -x[1]["expected"], x[0]), default=(None, None))
    if weak_a[0] and weak_a[1]["done"] == weak_a[1]["expected"]:
        weak_a = (None, None)                 # nothing missed: no "most missed"
    if top[0] and (top[1]["done"] == 0 or top[0] == weak_a[0]):
        top = (None, None)                    # one action can't be both

    totals = [{k: sum(c[k] for c in part.values()) for k in ("expected", "done")} for part in (recent, before)]
    return {
        "from": start.isoformat(), "to": today.isoformat(),
        "days": {"expected": exp_day, "done": done_day, "skipped": skip_day},
        "by_weekday": by_weekday, "best_weekday": best, "weak_weekday": weak,
        "by_value": by_value,
        "top_action": named(*top), "weak_action": named(*weak_a),
        "periods": {"days": window,
                    "recent": {**totals[0], "rate": _rate(totals[0]["done"], totals[0]["expected"])},
                    "before": {**totals[1], "rate": _rate(totals[1]["done"], totals[1]["expected"])}},
        "streak": streak(logs, today),
    }


def streak(logs, today):
    """Days in a row with at least one done check-in, ending today (or yesterday, when today has none yet)."""
    done = {_day(log["occurrence_date"]) for log in logs if log.get("status") == "done"}
    day = today if today in done else today - dt.timedelta(days=1)
    count = 0
    while day in done:
        count += 1
        day -= dt.timedelta(days=1)
    return count


def never_done(actions, logs, today):
    """RP-03: actions expected ≥ MIN_OCCURRENCES_FOR_RANKING times in the follow-through window and never done."""
    start = today - dt.timedelta(days=rules.FOLLOW_THROUGH_WINDOW_DAYS - 1)
    status, expected = _counts(actions, logs, start, today)
    found = []
    for action in actions:
        days = expected[action["_id"]]
        if len(days) >= rules.MIN_OCCURRENCES_FOR_RANKING and not any(status.get((action["_id"], d)) == "done" for d in days):
            found.append({"action_id": action["_id"], "goal_id": action.get("goal_id"), "value_id": action.get("value_id"),
                          "title": action.get("summary"), "expected": len(days)})
    return found
