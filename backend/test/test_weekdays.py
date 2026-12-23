"""I-04.31: weekly and bi-weekly actions on chosen weekdays (0 = Monday … 6)."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from dateutil.rrule import rrulestr
from helpers import action_doc, body, goal_doc, value_doc
from icalendar import Calendar

from ai import timing
from calendar_feed.ics import build_calendar
from report.occurrences import occurrences
from util.date_util import is_action_due, matches_recurrence

MADRID = ZoneInfo("Europe/Madrid")
D = dt.date
WED = dt.datetime(2026, 5, 6, 7)                                                   # a Wednesday


def _action(rule="weekly", days=(0, 2, 4), start=WED, **extra):
    return action_doc(**{"repeat": True, "repeat_rule": rule, "start_date": start, "end_date": None, "weekdays": list(days), **extra})


def test_weekly_on_three_days_from_the_start_on():
    action = _action()
    assert occurrences(action, D(2026, 5, 1), D(2026, 5, 17)) == [D(2026, 5, d) for d in (6, 8, 11, 13, 15)]
    assert is_action_due(action, D(2026, 5, 11)) and not is_action_due(action, D(2026, 5, 12))


def test_every_other_week_counts_from_the_monday_of_the_start_week():
    # start Wed 6 May: its week is 4–10 May, the next one is 18–24 May; Monday 4 May is before the start
    assert occurrences(_action("bi-weekly", (0, 4)), D(2026, 5, 1), D(2026, 6, 7)) == [
        D(2026, 5, 8), D(2026, 5, 18), D(2026, 5, 22), D(2026, 6, 1), D(2026, 6, 5)]


def test_other_rules_ignore_weekdays_and_none_means_the_start_day():
    assert matches_recurrence(D(2026, 5, 6), None, "daily", D(2026, 5, 7), [0])
    assert occurrences(_action(days=()), D(2026, 5, 1), D(2026, 5, 17)) == [D(2026, 5, 6), D(2026, 5, 13)]


@pytest.fixture
def goal(db):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())


NEW = {"goal_id": "g1", "summary": "Run", "type": "min", "repeat": True, "repeat_rule": "weekly", "start_date": "2026-05-06T07:00:00"}


def test_one_action_is_stored_with_sorted_unique_days(client, db, headers, goal):
    created = body(client.post("/users/u1/actions", headers=headers, json={**NEW, "weekdays": [4, 0, 2, 0]}))
    assert created["weekdays"] == [0, 2, 4] and db.actions.count_documents({}) == 1
    url = f"/users/u1/actions/{created['_id']}"
    assert body(client.patch(url, headers=headers, json={"weekdays": [6]}))["weekdays"] == [6]
    assert body(client.patch(url, headers=headers, json={"weekdays": []}))["weekdays"] is None
    for bad in ([7], [-1], ["mon"], 3):
        assert client.patch(url, headers=headers, json={"weekdays": bad}).status_code == 400


def test_the_reminder_fires_on_the_next_chosen_day(client, db, headers, goal):
    from util import reminder_schedule
    saved = _action(notify=True)
    fire = reminder_schedule.next_fire_at(saved, MADRID, dt.datetime(2026, 5, 8, 12))
    assert fire == dt.datetime(2026, 5, 11, 5)                                      # Monday 07:00 in Madrid


@pytest.mark.parametrize("rule, days, start", [
    ("weekly", (0, 2, 4), WED), ("weekly", (5, 6), WED), ("bi-weekly", (0, 4), WED), ("bi-weekly", (0,), WED),
    ("bi-weekly", (2, 6), dt.datetime(2026, 5, 10, 7)), ("weekly", (1,), dt.datetime(2026, 5, 6, 0)),
])
def test_the_feed_falls_on_exactly_the_same_days(rule, days, start):
    action = _action(rule, days, start)
    raw = build_calendar([action], {}, {}, MADRID, now=dt.datetime(2026, 5, 1, tzinfo=dt.timezone.utc))
    [event] = Calendar.from_ical(raw).walk("VEVENT")
    first = event.decoded("dtstart")
    begin = first if isinstance(first, dt.datetime) else dt.datetime.combine(first, dt.time())
    end = dt.datetime(2027, 1, 31, 23, 59, tzinfo=begin.tzinfo)
    got = [d.date() for d in rrulestr(event["rrule"].to_ical().decode(), dtstart=begin).between(begin, end, inc=True)]
    assert got == occurrences(action, start.date(), end.date())
    assert (first if not isinstance(first, dt.datetime) else first.date()) == got[0]


def test_a_series_that_ends_before_its_first_day_is_not_in_the_feed():
    action = _action(days=(0,), end_date=dt.datetime(2026, 5, 8))
    assert b"VEVENT" not in build_calendar([action], {}, {}, MADRID, now=dt.datetime(2026, 5, 1, tzinfo=dt.timezone.utc))


def test_the_weekday_hint_is_only_for_actions_on_one_day():
    rows = [{"expected": 8, "done": 1}] + [{"expected": 8, "done": 4}] * 2 + [{"expected": 8, "done": 7}] + [{"expected": 8, "done": 4}] * 3
    pattern = {"weak_weekday": 0, "best_weekday": 3, "by_weekday": rows}
    assert timing.weekday_hint(_action(days=(0,)), pattern)["to"] == 3               # planned on Mondays, started on a Wednesday
    assert timing.weekday_hint(_action(days=(0, 2)), pattern) is None
