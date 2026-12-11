"""requires_feature / check_limit / uses_quota and usage counters (I-07.06)."""
import datetime
import json
import os
import threading
import uuid

import pytest
from flask import Blueprint

from app_factory import create_app
from conftest import auth
from rbac import service, usage
from rbac.assignments import grant
from rbac.decorators import check_limit, requires_feature, uses_quota
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.time_util import utcnow

MONGO_TEST_URI = os.environ.get("MONGO_TEST_URI")       # e.g. the compose Mongo: runs the counter race for real

bp = Blueprint("rbac_probe", __name__)
STORE = {"count": 0}


@bp.route("/_probe/chat", methods=["POST"])
@returns_json
@token_required
@requires_feature("social.chat")
def chat():
    return json.dumps({"ok": True})


@bp.route("/_probe/values", methods=["POST"])
@returns_json
@token_required
def create_value():
    check_limit("values.max", usage=lambda uid: STORE["count"])
    STORE["count"] += 1
    return json.dumps({"ok": True}), 201


@bp.route("/_probe/suggest", methods=["POST"])
@returns_json
@token_required
@uses_quota("suggestions.requests_per_day")
def suggest():
    return json.dumps({"ok": True})


PROBE_APP = create_app({"TESTING": True})     # own app: the shared one can't take blueprints after its first request
PROBE_APP.register_blueprint(bp)


@pytest.fixture
def client(db):
    from db import connection
    PROBE_APP.extensions.pop(connection.EXTENSION_KEY, None)    # use this test's mongomock database
    yield PROBE_APP.test_client()
    PROBE_APP.extensions.pop(connection.EXTENSION_KEY, None)


@pytest.fixture(autouse=True)
def fresh_state():
    service.CACHE.clear()
    STORE["count"] = 0
    yield
    service.CACHE.clear()


def test_requires_feature(client, db, user, headers):
    res = client.post("/_probe/chat", headers=headers)
    assert res.status_code == 403
    body = {k: v for k, v in res.get_json().items() if k != "request_id"}
    assert body == {"code": "FEATURE_NOT_AVAILABLE", "feature": "social.chat",
                              "message": "This feature isn't available on your plan.", "error": "Forbidden",
                              "upgrade": {"plan": "advanced", "plan_name": "Advanced"}}            # I-07.13
    grant(db, user["_id"], "advanced", granted_by="t")
    assert client.post("/_probe/chat", headers=auth(user["_id"])).status_code == 200   # next request after grant


def test_requires_feature_needs_a_token(client):
    assert client.post("/_probe/chat").status_code == 401


def test_check_limit_counts_source_data(client, db, user, headers):
    STORE["count"] = 9
    assert client.post("/_probe/values", headers=headers).status_code == 201
    res = client.post("/_probe/values", headers=headers)
    assert res.status_code == 403
    body = res.get_json()
    assert body["code"] == "LIMIT_REACHED" and body["limit"] == 10 and body["feature"] == "values.max"
    assert body["resets_at"] is None                                     # a total, not a rate
    grant(db, user["_id"], "premium", granted_by="t")                    # unlimited
    assert client.post("/_probe/values", headers=headers).status_code == 201


def test_uses_quota_counter_and_reset_time(client, db, user, headers):
    db.roles.update_one({"_id": "free"}, {"$set": {"features": {"suggestions.requests_per_day": {"limit": 2}}}})
    service.bump_global_version(db)
    assert [client.post("/_probe/suggest", headers=headers).status_code for _ in range(3)] == [200, 200, 403]
    body = client.post("/_probe/suggest", headers=headers).get_json()
    tomorrow = (utcnow() + datetime.timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
    assert body["code"] == "LIMIT_REACHED" and body["limit"] == 2 and body["resets_at"].startswith(tomorrow)
    assert usage.usage(db, user["_id"], "suggestions.requests_per_day") == 2


def test_check_limit_raises_through_the_app_handler(client, db, user, headers):
    db.roles.update_one({"_id": "free"}, {"$set": {"features": {"values.max": {"limit": 0}}}})
    service.bump_global_version(db)
    res = client.post("/_probe/values", headers=headers)
    assert res.status_code == 403 and res.content_type.startswith("application/json")


def test_decorators_reject_the_wrong_feature_type():
    with pytest.raises(ValueError):
        requires_feature("values.max")
    with pytest.raises(ValueError):
        uses_quota("values.max")                                         # no period


def test_period_bounds():
    wed = datetime.datetime(2026, 12, 2, 15, 30)
    assert usage.period_bounds("day", wed) == (datetime.datetime(2026, 12, 2), datetime.datetime(2026, 12, 3))
    assert usage.period_bounds("week", wed) == (datetime.datetime(2026, 11, 30), datetime.datetime(2026, 12, 7))
    assert usage.period_bounds("month", wed) == (datetime.datetime(2026, 12, 1), datetime.datetime(2027, 1, 1))
    with pytest.raises(ValueError):
        usage.period_bounds("year", wed)


def test_counter_resets_with_the_period_and_expires(db, mongo_clock):
    feature = "suggestions.requests_per_day"
    day1 = datetime.datetime(2026, 12, 2, 23, 59)
    mongo_clock(day1)                     # counters have a TTL on expires_at: check it against day1, not the real calendar
    assert usage.consume(db, "u1", feature, 1, now=day1)[0] is True
    assert usage.consume(db, "u1", feature, 1, now=day1)[0] is False
    assert usage.consume(db, "u1", feature, 1, now=day1 + datetime.timedelta(minutes=2))[0] is True
    doc = db.usage_counters.find_one({"_id": "u1:suggestions.requests_per_day:2026-12-02"})
    assert doc["count"] == 1 and doc["expires_at"] == datetime.datetime(2026, 12, 10)
    assert usage.consume(db, "u1", feature, None, now=day1)[1] == 2      # unlimited still counts
    assert usage.consume(db, "u1", feature, 0, now=day1)[0] is False


def _race(db, user_id, limit=25, workers=16, attempts=4):
    """`workers` threads each try `attempts` times; exactly `limit` may succeed."""
    feature = "suggestions.requests_per_day"
    results, barrier = [], threading.Barrier(workers)

    def worker():
        barrier.wait()
        for _ in range(attempts):
            results.append(usage.consume(db, user_id, feature, limit)[0])

    threads = [threading.Thread(target=worker) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    return results, usage.usage(db, user_id, feature)


def test_counters_correct_under_parallel_requests(db):
    results, count = _race(db, "u-race")
    assert results.count(True) == 25 and count == 25


@pytest.mark.skipif(not MONGO_TEST_URI, reason="set MONGO_TEST_URI (database in the path) to race on a real Mongo")
def test_counters_correct_under_parallel_requests_on_mongo():
    import pymongo
    client = pymongo.MongoClient(MONGO_TEST_URI, serverSelectionTimeoutMS=3000)
    db = client.get_default_database()
    user_id = f"race-{uuid.uuid4().hex}"
    try:
        results, count = _race(db, user_id)
        assert results.count(True) == 25 and count == 25
    finally:
        db.usage_counters.delete_many({"user_id": user_id})
        client.close()
