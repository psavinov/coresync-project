import datetime
import json

import pytest
from bson import ObjectId
from freezegun import freeze_time

from util.date_util import is_current_date_matching, is_current_date_matching_recurrence
from util.json_util import custom_json_util


# ------------------------------------------------------------------ json_util

def test_json_util_formats_datetime_iso_seconds():
    assert custom_json_util(datetime.datetime(2024, 3, 4, 5, 6, 7, 999)) == "2024-03-04T05:06:07"


def test_json_util_delegates_bson_types():
    oid = ObjectId("65f000000000000000000000")
    assert custom_json_util(oid) == {"$oid": str(oid)}


def test_json_util_unknown_type_raises():
    with pytest.raises(TypeError):
        custom_json_util(object())


def test_json_util_used_by_json_dumps():
    out = json.dumps({"d": datetime.datetime(2024, 1, 2)}, default=custom_json_util)
    assert out == '{"d": "2024-01-02T00:00:00"}'


# ------------------------------------------------------------------ date_util

@freeze_time("2024-05-10 12:00:00")
@pytest.mark.parametrize("start, expected", [
    (datetime.datetime(2024, 5, 10, 8), True),
    (datetime.datetime(2023, 5, 10, 8), False),
    (datetime.datetime(2024, 5, 11, 8), False),
    (datetime.datetime(2024, 4, 10, 8), False),
])
def test_is_current_date_matching(start, expected):
    assert is_current_date_matching(start) is expected


def _action(rule, start, end):
    return {"repeat_rule": rule, "start_date": start, "end_date": end}


def test_recurrence_without_rule_is_false():
    assert is_current_date_matching_recurrence({"start_date": datetime.datetime.now()}) is False


@freeze_time("2024-05-10")
@pytest.mark.parametrize("rule, start, expected", [
    ("daily", datetime.datetime(2024, 5, 1), True),
    ("weekly", datetime.datetime(2024, 5, 3), True),
    ("weekly", datetime.datetime(2024, 5, 4), False),
    ("bi-weekly", datetime.datetime(2024, 4, 26), True),
    ("bi-weekly", datetime.datetime(2024, 5, 3), False),
    ("monthly", datetime.datetime(2024, 4, 10), True),
    ("monthly", datetime.datetime(2024, 4, 11), False),
    ("yearly", datetime.datetime(2023, 5, 10), True),
    ("yearly", datetime.datetime(2023, 5, 11), False),
])
def test_recurrence_rules(rule, start, expected):
    assert is_current_date_matching_recurrence(_action(rule, start, datetime.datetime(2025, 1, 1))) is expected


@freeze_time("2024-05-10")
def test_recurrence_before_start_is_false():
    assert is_current_date_matching_recurrence(
        _action("daily", datetime.datetime(2024, 5, 11), datetime.datetime(2025, 1, 1))) is False


@freeze_time("2024-05-10")
def test_recurrence_after_end_is_false():
    assert is_current_date_matching_recurrence(
        _action("daily", datetime.datetime(2024, 1, 1), datetime.datetime(2024, 5, 9))) is False


@freeze_time("2024-05-10")
def test_recurrence_fires_on_end_day():
    assert is_current_date_matching_recurrence(
        _action("daily", datetime.datetime(2024, 5, 1), datetime.datetime(2024, 5, 10, 18))) is True


@freeze_time("2024-05-10")
def test_recurrence_unknown_rule_raises():
    with pytest.raises(ValueError):
        is_current_date_matching_recurrence(
            _action("fortnightly", datetime.datetime(2024, 5, 1), datetime.datetime(2025, 1, 1)))


@freeze_time("2024-05-10")
def test_recurrence_accepts_frontend_biweekly_spelling():
    assert is_current_date_matching_recurrence(
        _action("biweekly", datetime.datetime(2024, 4, 26), datetime.datetime(2025, 1, 1))) is True


@freeze_time("2024-02-29")
def test_recurrence_monthly_end_of_month_clamps():
    assert is_current_date_matching_recurrence(
        _action("monthly", datetime.datetime(2024, 1, 31), datetime.datetime(2025, 1, 1))) is True


@freeze_time("2025-02-28")
def test_recurrence_yearly_leap_day_clamps():
    assert is_current_date_matching_recurrence(
        _action("yearly", datetime.datetime(2024, 2, 29), datetime.datetime(2030, 1, 1))) is True


def test_recurrence_without_end_date_does_not_crash():
    with freeze_time("2024-05-10"):
        assert is_current_date_matching_recurrence(
            _action("daily", datetime.datetime(2024, 5, 1), None)) is True


