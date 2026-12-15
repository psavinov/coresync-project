"""Stable error codes in every error body (I-01.10, plans/01 §1.3 "Backend messages")."""
import base64
from unittest import mock

import pytest

import controller.user_controller as user_controller
from helpers import body, goal_doc, value_doc
from util.http import STATUS_CODES, error, validation_fields

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "New", "email": "new@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "payload"}


def basic(email, password):
    return {"Authorization": "Basic " + base64.b64encode(f"{email}:{password}".encode()).decode()}


def code(resp):
    data = body(resp)
    assert {"code", "message", "error"} <= set(data), data
    return data["code"]


def test_error_helper_defaults_the_code_from_the_status():
    import json
    for status, expected in STATUS_CODES.items():
        assert json.loads(error(status, "x")[0])["code"] == expected
    assert json.loads(error(418, "x")[0])["code"] == "BAD_REQUEST"
    assert json.loads(error(502, "x")[0])["code"] == "SERVER_ERROR"
    data = json.loads(error(400, "x", code="CUSTOM", fields=[1])[0])
    assert data == {"code": "CUSTOM", "message": "x", "error": "Bad Request", "fields": [1]}


def test_framework_errors_have_codes(client, headers):
    assert code(client.get("/no-such-route")) == "NOT_FOUND"
    assert code(client.delete("/ping")) == "METHOD_NOT_ALLOWED"
    assert code(client.get("/users/u1/values")) == "UNAUTHORIZED"
    assert code(client.post("/users/u1/values", headers=headers, data="nope", content_type="application/json")) == "BAD_REQUEST"


def test_unexpected_errors_are_server_error(client, headers):
    with mock.patch("controller.value_controller.get_db", side_effect=RuntimeError("boom")):
        resp = client.get("/users/u1/values", headers=headers)
    assert resp.status_code == 500 and code(resp) == "SERVER_ERROR"
    assert "boom" not in resp.get_data(as_text=True)


def test_validation_errors_list_field_rule_params(client, headers):
    resp = client.post("/users/u1/values", headers=headers,
                       json={"title": "x" * 300, "weight": 9, "color": "red", "custom": True})
    assert resp.status_code == 400 and code(resp) == "VALIDATION_ERROR"
    fields = {f["field"]: f for f in body(resp)["fields"]}
    assert fields["weight"] == {"field": "weight", "rule": "range", "params": {"min": 1, "max": 5}}
    assert fields["title"] == {"field": "title", "rule": "max_length", "params": {"max": 200}}
    assert fields["color"]["rule"] == "format"
    missing = body(client.post("/users/u1/values", headers=headers, json={"title": "x"}))["fields"]
    assert {"field": "weight", "rule": "required", "params": {}} in missing


def test_validation_fields_maps_low_bound_to_range():
    from pydantic import ValidationError
    from db.model.value import Value
    with pytest.raises(ValidationError) as info:
        Value(user_id="u", title="t", weight=0, color="#fff")
    assert validation_fields(info.value) == [{"field": "weight", "rule": "range", "params": {"min": 1, "max": 5}}]


def test_auth_error_codes(client, user):
    assert code(client.post("/auth/login", headers=basic("user@example.com", "nope"))) == "INVALID_CREDENTIALS"
    assert code(client.post("/auth/google", json={})) == "GOOGLE_CREDENTIAL_REQUIRED"
    with mock.patch("auth.auth_controller.id_token.verify_oauth2_token", side_effect=ValueError("bad")):
        assert code(client.post("/auth/google", json={"credential": "x"})) == "INVALID_GOOGLE_CREDENTIAL"
    with mock.patch("auth.auth_controller.id_token.verify_oauth2_token",
                    return_value={"sub": "g-1", "email": "ghost@example.com", "email_verified": True}):
        assert code(client.post("/auth/google", json={"credential": "x"})) == "USER_NOT_FOUND"


def test_signup_error_codes(client, user):
    assert code(client.post("/users", json=dict(SIGNUP))) == "CAPTCHA_FAILED"     # no valid ALTCHA payload
    with mock.patch.object(user_controller, "check_human", return_value=None):
        assert code(client.post("/users", json={**SIGNUP, "email": "user@example.com"})) == "EMAIL_TAKEN"
        assert code(client.post("/users", json={**SIGNUP, "password": ""})) == "PASSWORD_REQUIRED"
        assert code(client.post("/users", json={**SIGNUP, "password": "short"})) == "PASSWORD_TOO_SHORT"
        assert code(client.post("/users", json={**SIGNUP, "agreed_with_terms": False})) == "TERMS_REQUIRED"


def test_canvas_error_codes(client, db, headers):
    db.values.insert_many([value_doc(), value_doc(_id="v2", title="Health")])
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1")])
    dup = {"title": "family", "weight": 3, "color": "#00ff00", "custom": True}
    assert code(client.post("/users/u1/values", headers=headers, json=dup)) == "DUPLICATE_TITLE"
    assert code(client.delete("/users/u1/values/v1", headers=headers)) == "VALUE_HAS_GOALS"
    assert code(client.delete("/users/u1/goals/g1", headers=headers)) == "GOAL_HAS_SUB_GOALS"
    resp = client.get("/users/u1/goals/nope/restore", headers=headers)
    assert code(resp) in ("NOT_FOUND", "METHOD_NOT_ALLOWED")
    missing = client.post("/users/u1/goals/nope/archive", headers=headers)
    assert code(missing) == "NOT_FOUND" and body(missing)["params"] == {"entity": "goal"}
    client.post("/users/u1/goals/g2/archive", headers=headers)
    client.post("/users/u1/goals/g1/archive", headers=headers)
    assert code(client.post("/users/u1/goals/g2/restore", headers=headers)) == "RESTORE_PARENT_FIRST"
    bad_parent = {"title": "x", "weight": 1, "value_id": "v2", "parent_goal_id": "g9"}
    assert code(client.post("/users/u1/goals", headers=headers, json=bad_parent)) == "NOT_FOUND"


def test_forbidden_and_rate_limited_have_codes(client, db, headers, other_user):
    from app_factory import create_app
    assert code(client.get("/users/u2/values", headers=headers)) == "FORBIDDEN"
    limited = create_app({"RATELIMIT_ENABLED": True, "TESTING": True}).test_client()
    statuses = [limited.post("/auth/login") for _ in range(11)]
    assert statuses[-1].status_code == 429 and code(statuses[-1]) == "RATE_LIMITED"
