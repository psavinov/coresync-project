"""Cursor pagination on list endpoints (I-15.04): {items, next_cursor}, keyset cursors, stable under inserts."""
import datetime as dt
import random

import pytest
from flask.testing import FlaskClient

from conftest import API_PREFIX
from helpers import body, goal_doc, value_doc
from util.pagination import decode_cursor, encode_cursor, keyset_query, with_tiebreak

T0 = dt.datetime(2024, 1, 1)


def walk(client, path, headers, limit):
    """Every page of a list, following next_cursor; returns the ids in order and the number of pages."""
    seen, cursor, pages = [], None, 0
    while True:
        sep = "&" if "?" in path else "?"
        res = client.get(f"{path}{sep}limit={limit}" + (f"&cursor={cursor}" if cursor else ""), headers=headers)
        assert res.status_code == 200, body(res)
        data = body(res)
        seen += [item.get("_id") or item.get("id") for item in data["items"]]
        pages += 1
        cursor = data["next_cursor"]
        if not cursor:
            return seen, pages


pytestmark = pytest.mark.skipif(not API_PREFIX, reason="the old paths keep the pre-v1 array shape (tested below)")


def test_goals_page_in_creation_order_with_stable_cursors(client, db, headers):
    db.goals.insert_many([goal_doc(_id=f"g{i:02}", create_date=T0 + dt.timedelta(minutes=i)) for i in range(7)])
    ids, pages = walk(client, "/users/u1/goals", headers, limit=3)
    assert ids == [f"g{i:02}" for i in range(7)] and pages == 3
    data = body(client.get("/users/u1/goals?all=true", headers=headers))
    assert len(data["items"]) == 7 and data["next_cursor"] is None


def test_stable_ordering_under_concurrent_inserts(client, db, headers):
    """Items inserted while a client pages never cause repeats or skips of the items that were already there."""
    db.goals.insert_many([goal_doc(_id=f"g{i:02}", create_date=T0 + dt.timedelta(minutes=i)) for i in range(10)])
    first = body(client.get("/users/u1/goals?limit=4", headers=headers))
    assert [g["_id"] for g in first["items"]] == ["g00", "g01", "g02", "g03"]
    # Meanwhile: one item lands before the cursor, two after it, one with the very same timestamp as the cursor.
    db.goals.insert_many([goal_doc(_id="early", create_date=T0 - dt.timedelta(days=1)),
                          goal_doc(_id="g03b", create_date=T0 + dt.timedelta(minutes=3)),
                          goal_doc(_id="late1", create_date=T0 + dt.timedelta(hours=1)),
                          goal_doc(_id="late2", create_date=T0 + dt.timedelta(hours=2))])
    db.goals.delete_one({"_id": "g05"})                                    # and one is deleted
    rest, cursor = [], first["next_cursor"]
    while cursor:
        page = body(client.get(f"/users/u1/goals?limit=4&cursor={cursor}", headers=headers))
        rest += [g["_id"] for g in page["items"]]
        cursor = page["next_cursor"]
    seen = [g["_id"] for g in first["items"]] + rest
    assert len(seen) == len(set(seen))                                     # nothing twice
    assert {f"g{i:02}" for i in range(10)} - {"g05"} <= set(seen)           # nothing that existed skipped
    assert "early" not in seen and rest[:2] == ["g03b", "g04"]              # before the cursor: not on later pages
    assert seen[-2:] == ["late1", "late2"]


def test_values_follow_the_canvas_order_including_missing_positions(client, db, headers):
    rng = random.Random(7)
    docs = [value_doc(_id=f"v{i:02}", position=rng.choice([None, 0, 1, 2]), weight=rng.randint(1, 5),
                      title=rng.choice(["Health", "Family", "Craft"])) for i in range(23)]
    for d in docs:
        if d["position"] is None:
            del d["position"]                                              # older documents had no position
    db.values.insert_many(docs)
    everything = [v["_id"] for v in body(client.get("/users/u1/values?all=true", headers=headers))["items"]]
    assert len(everything) == 23
    for limit in (1, 4, 10):
        assert walk(client, "/users/u1/values", headers, limit)[0] == everything


def test_reports_and_inbox_use_cursors_too(client, db, headers):
    from notifications.service import notify
    db.reports.insert_many([{"_id": f"r{i}", "user_id": "u1", "trigger": "manual", "algorithm_version": "v1",
                             "created_at": T0 + dt.timedelta(days=i), "period": {"start": T0, "end": T0},
                             "metrics": {"alignment": 50}, "insights": {"problems": []}} for i in range(5)])
    ids, pages = walk(client, "/users/u1/reports", headers, limit=2)
    assert ids == ["r4", "r3", "r2", "r1", "r0"] and pages == 3                # newest first
    for i in range(5):
        notify("u1", "system.notice", "WELCOME", {}, dedupe_key=f"n{i}", db=db)
    ids, pages = walk(client, "/users/u1/inbox", headers, limit=2)
    assert len(ids) == 5 == len(set(ids)) and ids == sorted(ids, reverse=True)
    page = body(client.get("/users/u1/inbox?limit=2", headers=headers))
    assert page["next_before"] == page["next_cursor"]                       # older name still sent


def test_limits_and_bad_cursors(client, db, headers):
    db.goals.insert_many([goal_doc(_id=f"g{i:03}", create_date=T0 + dt.timedelta(seconds=i)) for i in range(250)])
    assert len(body(client.get("/users/u1/goals?limit=1000", headers=headers))["items"]) == 200
    assert len(body(client.get("/users/u1/goals", headers=headers))["items"]) == 50
    assert len(body(client.get("/users/u1/goals?limit=0", headers=headers))["items"]) == 1
    for bad in ("nope", "W10=", "WyJ4Il0"):                              # garbage, wrong length, wrong length
        res = client.get(f"/users/u1/goals?cursor={bad}", headers=headers)
        assert res.status_code == 400 and body(res)["code"] == "INVALID_CURSOR"
    assert client.get("/users/u1/inbox?cursor=not-a-ulid", headers=headers).status_code == 400


def test_cursor_round_trip_and_keyset_query():
    sort = with_tiebreak([("position", 1), ("weight", -1), ("created", 1)])
    doc = {"_id": "x", "position": None, "weight": 3, "created": T0}
    values = decode_cursor(encode_cursor(doc, sort), sort)
    assert values == [None, 3, T0, "x"]
    query = keyset_query(sort, values)
    assert query["$or"][0] == {"position": {"$ne": None}}                   # asc after null: every non-null


def test_old_paths_keep_the_array_shape(app, db, headers):
    db.goals.insert_many([goal_doc(_id=f"g{i}") for i in range(3)])
    db.values.insert_one(value_doc())
    raw = FlaskClient(app, app.response_class)
    for path in ("/users/u1/goals", "/users/u1/values", "/users/u1/actions", "/users/u1/reports"):
        assert isinstance(body(raw.get(path, headers=headers)), list), path
        assert isinstance(body(raw.get(f"/api/v1{path}", headers=headers)), dict), path


@pytest.mark.parametrize("query, expected", [
    ("", (50, 0)),
    ("?limit=10&offset=30", (10, 30)),
    ("?limit=0&offset=-5", (1, 0)),
    ("?limit=999", (100, 0)),
    ("?limit=x&offset=30", (50, 0)),
    ("?limit=10&offset=x", (50, 0)),     # one bad value resets both (as the admin lists always did)
])
def test_offset_page_of_admin_lists(app, query, expected):
    from util.pagination import offset_page
    with app.test_request_context(f"/x{query}"):
        assert offset_page(100) == expected
    with app.test_request_context(f"/x{query.replace('offset', 'skip')}"):
        assert offset_page(100, "skip") == expected
