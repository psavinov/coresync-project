"""Test helpers.

`known_bug(id, reason)` marks a test that describes the *correct* behaviour
but currently fails because of an issue documented in
plans/01-backend-improvement-plan.md. xfail is strict, so once the bug is
fixed the test turns into an XPASS failure: remove the marker at that point.
"""
import datetime
import json

import pytest


def known_bug(issue_id, reason):
    return pytest.mark.xfail(strict=True, reason=f"{issue_id}: {reason}")


def body(response):
    return json.loads(response.get_data(as_text=True))


def items(response):
    """A list endpoint's items: `{items, next_cursor}` under /api/v1 (I-15.04), a bare array on the old paths."""
    data = body(response)
    return data["items"] if isinstance(data, dict) and "items" in data else data


def value_doc(user_id="u1", _id="v1", **overrides):
    doc = {
        "_id": _id, "user_id": user_id, "title": "Family", "custom": False,
        "weight": 3, "color": "#ff0000",
        "create_date": datetime.datetime(2024, 1, 1),
        "last_modified_date": datetime.datetime(2024, 1, 1),
    }
    doc.update(overrides)
    return doc


def goal_doc(user_id="u1", _id="g1", value_id="v1", **overrides):
    doc = {
        "_id": _id, "user_id": user_id, "value_id": value_id, "title": "Goal",
        "weight": 3, "min": "a", "mid": "b", "max": "c", "achieved": False,
        "create_date": datetime.datetime(2024, 1, 1),
        "last_modified_date": datetime.datetime(2024, 1, 1),
    }
    doc.update(overrides)
    return doc


def action_doc(user_id="u1", _id="a1", **overrides):
    doc = {
        "_id": _id, "user_id": user_id, "goal_id": "g1", "value_id": "v1",
        "summary": "Do it", "repeat": False, "notify": True, "google": False,
        "type": "min",
        "start_date": datetime.datetime(2024, 5, 10, 9, 0),
        "end_date": datetime.datetime(2024, 5, 10, 10, 0),
        "create_date": datetime.datetime(2024, 1, 1),
        "last_modified_date": datetime.datetime(2024, 1, 1),
    }
    doc.update(overrides)
    return doc


def unstamped(message):
    """A published pub/sub message without its `published_at` stamp (I-08.20), after checking the stamp."""
    import time
    message = dict(message)
    stamp = message.pop("published_at")
    assert isinstance(stamp, float) and abs(time.time() - stamp) < 60
    return message
