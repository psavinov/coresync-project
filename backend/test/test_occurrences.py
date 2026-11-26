"""Expected vs done occurrences (I-02.04)."""
import calendar
import datetime as dt
import random

import pytest

from report.occurrences import aggregate, occurrences

D = dt.date


def action(rule=None, start=dt.datetime(2024, 1, 31, 9), end=None, _id="a1", goal="g1", value="v1"):
    return {"_id": _id, "goal_id": goal, "value_id": value, "repeat": rule is not None, "repeat_rule": rule,
            "start_date": start, "end_date": end}


@pytest.mark.parametrize("rule, start, end, period, expected", [
    # one-off: only its own day
    (None, dt.datetime(2024, 5, 10, 9), None, (D(2024, 5, 1), D(2024, 5, 31)), 1),
    (None, dt.datetime(2024, 5, 10, 9), None, (D(2024, 5, 11), D(2024, 5, 31)), 0),
    # daily, end date inclusive
    ("daily", dt.datetime(2024, 5, 1, 7), dt.datetime(2024, 5, 10, 8), (D(2024, 5, 1), D(2024, 5, 31)), 10),
    # weekly from Wed 1 May: 1, 8, 15, 22, 29
    ("weekly", dt.datetime(2024, 5, 1, 7), None, (D(2024, 5, 1), D(2024, 5, 31)), 5),
    # every 2 weeks: 1, 15, 29
    ("bi-weekly", dt.datetime(2024, 5, 1, 7), None, (D(2024, 5, 1), D(2024, 5, 31)), 3),
    ("biweekly", dt.datetime(2024, 5, 1, 7), None, (D(2024, 5, 2), D(2024, 5, 31)), 2),   # alias spelling
    # monthly on the 31st: Jan 31, Feb 29, Mar 31, Apr 30, May 31, Jun 30
    ("monthly", dt.datetime(2024, 1, 31, 9), None, (D(2024, 1, 1), D(2024, 6, 30)), 6),
    # yearly on Feb 29: 2024-02-29, 2025-02-28, 2026-02-28
    ("yearly", dt.datetime(2024, 2, 29, 9), None, (D(2024, 1, 1), D(2026, 12, 31)), 3),
    # period before the start / after the end
    ("daily", dt.datetime(2024, 5, 10, 7), None, (D(2024, 5, 1), D(2024, 5, 9)), 0),
    ("daily", dt.datetime(2024, 5, 1, 7), dt.datetime(2024, 5, 3, 8), (D(2024, 5, 4), D(2024, 5, 9)), 0),
    # unknown rule / repeat without rule: nothing expected
    ("hourly", dt.datetime(2024, 5, 1, 7), None, (D(2024, 5, 1), D(2024, 5, 31)), 0),
])
def test_manual_counts(rule, start, end, period, expected):
    a = action(rule, start, end)
    if rule is None:
        a["repeat"] = False
    assert len(occurrences(a, *period)) == expected


def test_monthly_dates_clamp_to_month_end():
    days = occurrences(action("monthly"), D(2024, 1, 1), D(2024, 4, 30))
    assert days == [D(2024, 1, 31), D(2024, 2, 29), D(2024, 3, 31), D(2024, 4, 30)]


def test_dst_change_days_are_counted_once_on_the_local_day():
    # Europe/Madrid springs forward on 2024-03-31 at 02:00: a 02:30 local reminder still belongs to that day.
    a = action("daily", dt.datetime(2024, 3, 30, 2, 30), dt.datetime(2024, 4, 1, 3))
    assert occurrences(a, D(2024, 3, 1), D(2024, 4, 30)) == [D(2024, 3, 30), D(2024, 3, 31), D(2024, 4, 1)]


def reference(rule, first, last, start, end):
    """Independent generator: step through occurrences instead of testing every day."""
    hi = min(end, last) if last else end
    out = []
    if rule in ("daily", "weekly", "bi-weekly"):
        step = {"daily": 1, "weekly": 7, "bi-weekly": 14}[rule]
        day = first
        while day <= hi:
            if day >= start:
                out.append(day)
            day += dt.timedelta(days=step)
    elif rule == "monthly":
        y, m = first.year, first.month
        while True:
            day = D(y, m, min(first.day, calendar.monthrange(y, m)[1]))
            if day > hi:
                break
            if day >= start:
                out.append(day)
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    else:  # yearly
        y = first.year
        while True:
            day = D(y, first.month, min(first.day, calendar.monthrange(y, first.month)[1]))
            if day > hi:
                break
            if day >= start:
                out.append(day)
            y += 1
    return out


def test_property_matches_an_independent_generator_for_random_schedules():
    rng = random.Random(20261126)
    for _ in range(400):
        rule = rng.choice(["daily", "weekly", "bi-weekly", "monthly", "yearly"])
        first = D(2023, 1, 1) + dt.timedelta(days=rng.randrange(0, 900))
        last = first + dt.timedelta(days=rng.randrange(0, 800)) if rng.random() < 0.6 else None
        start = D(2023, 1, 1) + dt.timedelta(days=rng.randrange(0, 1000))
        end = start + dt.timedelta(days=rng.randrange(0, 400))
        a = action(rule, dt.datetime.combine(first, dt.time(rng.randrange(24), rng.randrange(60))),
                   dt.datetime.combine(last, dt.time(23)) if last else None)
        got = occurrences(a, start, end)
        assert got == reference(rule, first, last, start, end), (rule, first, last, start, end)
        assert got == sorted(set(got)) and all(start <= d <= end for d in got)


def test_aggregate_counts_only_logs_on_expected_days_and_rolls_up():
    actions = [action("weekly", dt.datetime(2024, 5, 1, 7), _id="w"),                       # 1, 8, 15, 22, 29
               action(None, dt.datetime(2024, 5, 10, 9), _id="o", goal="g2"),
               action("daily", dt.datetime(2024, 5, 1, 7), _id="d", goal="g2", value="v2")]  # 31 days
    actions[1]["repeat"] = False
    logs = [
        {"action_id": "w", "occurrence_date": "2024-05-01", "status": "done"},
        {"action_id": "w", "occurrence_date": "2024-05-08", "status": "skipped"},
        {"action_id": "w", "occurrence_date": "2024-05-09", "status": "done"},      # not an occurrence: ignored
        {"action_id": "w", "occurrence_date": "2024-06-05", "status": "done"},      # outside the period: ignored
        {"action_id": "o", "occurrence_date": "2024-05-10", "status": "done"},
        {"action_id": "d", "occurrence_date": "2024-05-02", "status": "done"},
    ]
    result = aggregate(actions, logs, D(2024, 5, 1), D(2024, 5, 31))
    assert result["actions"]["w"] == {"expected": 5, "done": 1, "skipped": 1}
    assert result["actions"]["o"] == {"expected": 1, "done": 1, "skipped": 0}
    assert result["goals"]["g1"] == {"expected": 5, "done": 1, "skipped": 1}
    assert result["goals"]["g2"] == {"expected": 32, "done": 2, "skipped": 0}
    assert result["values"] == {"v1": {"expected": 6, "done": 2, "skipped": 1}, "v2": {"expected": 31, "done": 1, "skipped": 0}}
    assert result["total"] == {"expected": 37, "done": 3, "skipped": 1}
    for counts in result["actions"].values():
        assert counts["done"] + counts["skipped"] <= counts["expected"]
