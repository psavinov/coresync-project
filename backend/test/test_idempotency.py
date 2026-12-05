"""Idempotency-Key for creates (I-15.05)."""
import datetime as dt

from conftest import auth
from helpers import body

from util.idempotency import COLLECTION, PENDING_TIMEOUT, is_idempotent
from util.time_util import utcnow

NEW_VALUE = {"title": "Health", "weight": 4, "color": "#00ff00", "custom": True}


def post_value(client, headers, key, payload=None, path="/users/u1/values"):
    return client.post(path, headers={**headers, "Idempotency-Key": key}, json=payload or dict(NEW_VALUE))


def test_a_retry_returns_the_original_response_and_creates_nothing(client, db, headers):
    first = post_value(client, headers, "k-1")
    assert first.status_code == 200 and "Idempotent-Replayed" not in first.headers
    retry = post_value(client, headers, "k-1")
    assert retry.status_code == 200
    assert retry.headers["Idempotent-Replayed"] == "true"
    assert body(retry) == body(first)
    assert db.values.count_documents({"user_id": "u1"}) == 1
    # Replays still carry the usual headers (security headers run on every response).
    assert retry.headers["X-Content-Type-Options"] == "nosniff"


def test_without_a_key_or_with_a_new_key_requests_run_normally(client, db, headers):
    client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE))
    post_value(client, headers, "k-a", {**NEW_VALUE, "title": "A"})
    post_value(client, headers, "k-b", {**NEW_VALUE, "title": "B"})
    assert db.values.count_documents({"user_id": "u1"}) == 3


def test_same_key_with_a_different_body_is_refused(client, db, headers):
    post_value(client, headers, "k-2")
    resp = post_value(client, headers, "k-2", {**NEW_VALUE, "title": "Other"})
    assert resp.status_code == 422 and body(resp)["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert db.values.count_documents({"user_id": "u1"}) == 1


def test_keys_are_scoped_per_user(client, db, headers, other_user):
    post_value(client, headers, "shared")
    resp = post_value(client, auth("u2"), "shared", path="/users/u2/values")
    assert resp.status_code == 200 and "Idempotent-Replayed" not in resp.headers
    assert db.values.count_documents({}) == 2


def test_a_4xx_is_replayed_but_a_5xx_or_429_is_not_stored(client, db, headers, monkeypatch):
    bad = post_value(client, headers, "k-bad", {"title": ""})
    again = post_value(client, headers, "k-bad", {"title": ""})
    assert bad.status_code == again.status_code == 400
    assert again.headers["Idempotent-Replayed"] == "true"

    import controller.value_controller as vc
    monkeypatch.setattr(vc, "next_position", lambda user_id: 1 / 0)       # the handler crashes once
    crashed = post_value(client, headers, "k-500")
    assert crashed.status_code == 500
    assert db[COLLECTION].count_documents({"state": "pending"}) == 0
    monkeypatch.undo()
    retried = post_value(client, headers, "k-500")
    assert retried.status_code == 200 and "Idempotent-Replayed" not in retried.headers


def test_in_progress_and_abandoned_pending_records(client, db, headers):
    post_value(client, headers, "k-3")
    record = db[COLLECTION].find_one({})
    db[COLLECTION].update_one({"_id": record["_id"]}, {"$set": {"state": "pending", "created_at": utcnow()},
                                                        "$unset": {"response": ""}})
    busy = post_value(client, headers, "k-3")
    assert busy.status_code == 409 and body(busy)["code"] == "IDEMPOTENCY_IN_PROGRESS"
    assert busy.headers["Retry-After"] == "1"
    # The worker that held it died before writing anything: after the timeout a retry takes the record over and runs.
    db.values.delete_many({})
    db[COLLECTION].update_one({"_id": record["_id"]},
                              {"$set": {"created_at": utcnow() - PENDING_TIMEOUT - dt.timedelta(seconds=1)}})
    taken = post_value(client, headers, "k-3")
    assert taken.status_code == 200
    assert db[COLLECTION].find_one({"_id": record["_id"]})["state"] == "done"


def test_invalid_keys_and_anonymous_requests(client, db, headers):
    resp = post_value(client, headers, "has space")
    assert resp.status_code == 400 and body(resp)["code"] == "IDEMPOTENCY_KEY_INVALID"
    assert post_value(client, headers, "x" * 256).status_code == 400
    anonymous = client.post("/users/u1/values", headers={"Idempotency-Key": "k-anon"}, json=dict(NEW_VALUE))
    assert anonymous.status_code == 401
    assert db[COLLECTION].count_documents({}) == 0


def test_endpoints_without_the_marker_ignore_the_header(client, db, headers):
    first = client.post("/users/u1/mfa/setup", headers={**headers, "Idempotency-Key": "k-mfa"}, json={})
    assert "Idempotent-Replayed" not in first.headers
    assert db[COLLECTION].count_documents({}) == 0


def test_records_expire_after_a_day_and_are_erased_with_the_account(client, db, headers):
    post_value(client, headers, "k-4")
    record = db[COLLECTION].find_one({})
    assert record["user_id"] == "u1"
    assert dt.timedelta(hours=23) < record["expires_at"] - record["created_at"] <= dt.timedelta(hours=24)
    from util.account_deletion import OWNED_BY_USER_ID
    assert COLLECTION in OWNED_BY_USER_ID
    assert record["_id"] != "k-4" and "k-4" not in str(record)                 # the raw key isn't stored


def test_the_creates_are_marked_and_cors_allows_the_header(app):
    for endpoint in ("value.create_value", "goal.create_goal", "action.create_action", "action.create_actions",
                     "action_log.check_in", "report.create_report_snapshot", "social_invites.create_invite",
                     "social.create_report", "support.create_widget_ticket"):
        assert is_idempotent(app.view_functions[endpoint]), endpoint
    assert not is_idempotent(app.view_functions["mfa.setup"])
    assert not is_idempotent(app.view_functions["social_chat.send_message"])  # stays encrypted at rest (I-13.19)
    with app.test_client() as c:
        pre = c.options("/api/v1/users/u1/values", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Idempotency-Key"})
        assert "idempotency-key" in pre.headers.get("Access-Control-Allow-Headers", "").lower()


def test_the_spec_documents_the_header():
    from api_docs import build_spec
    from app_factory import create_app
    spec = build_spec(create_app({"TESTING": True}))
    op = spec["paths"]["/api/v1/users/{user_id}/goals"]["post"]
    assert "Idempotency-Key" in [p["name"] for p in op["parameters"]]
    assert op["x-error-codes"]["422"] == ["IDEMPOTENCY_KEY_REUSED"]


def test_records_are_text_so_the_data_export_can_include_them(client, db, headers):
    post_value(client, headers, "k-export")
    assert isinstance(db[COLLECTION].find_one({})["response"]["body"], str)
    resp = client.get("/users/u1/export", headers=headers)
    assert resp.status_code == 200
    import io
    import zipfile
    names = zipfile.ZipFile(io.BytesIO(resp.data)).namelist()
    assert any(name.endswith(f"{COLLECTION}.json") for name in names)
