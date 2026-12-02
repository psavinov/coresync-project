"""Tests for the Medium/Low fixes: notifications & recurrence (BE-10/11),
validation (BE-13), session lifetime (BE-16), indexes (BE-17), timezones
(BE-18), reCAPTCHA (BE-19) and CORS (BE-20)."""
import datetime
import logging
from unittest import mock

import pytest
from freezegun import freeze_time

import config
import controller.user_controller as user_controller
from app_factory import create_app
from conftest import auth
from helpers import action_doc, body, goal_doc, value_doc
from util.date_util import is_action_due, matches_recurrence
from util.time_util import local_to_utc, resolve_timezone
from zoneinfo import ZoneInfo

D = datetime.date


# --------------------------------------------------------------- recurrence

@pytest.mark.parametrize("rule, start, today, expected", [
    ("monthly", D(2024, 1, 31), D(2024, 4, 30), True),
    ("monthly", D(2024, 1, 30), D(2024, 2, 29), True),
    ("monthly", D(2024, 1, 15), D(2024, 2, 15), True),
    ("monthly", D(2024, 1, 15), D(2024, 2, 14), False),
    ("yearly", D(2024, 2, 29), D(2028, 2, 29), True),
    ("yearly", D(2024, 2, 29), D(2025, 3, 1), False),
    ("biweekly", D(2024, 1, 1), D(2024, 1, 15), True),
    ("bi_weekly", D(2024, 1, 1), D(2024, 1, 8), False),
])
def test_matches_recurrence_edge_cases(rule, start, today, expected):
    assert matches_recurrence(start, None, rule, today) is expected


def test_matches_recurrence_end_inclusive_and_open_ended():
    assert matches_recurrence(D(2024, 1, 1), D(2024, 1, 10), "daily", D(2024, 1, 10)) is True
    assert matches_recurrence(D(2024, 1, 1), D(2024, 1, 10), "daily", D(2024, 1, 11)) is False
    assert matches_recurrence(D(2024, 1, 1), None, "daily", D(2030, 1, 1)) is True


def test_is_action_due_cases():
    today = D(2024, 5, 10)
    assert is_action_due({"start_date": None}, today) is False
    assert is_action_due({"start_date": datetime.datetime(2024, 5, 10, 23, 59)}, today) is True
    assert is_action_due({"repeat": True, "start_date": datetime.datetime(2024, 5, 1)}, today) is False
    with pytest.raises(ValueError):
        is_action_due({"repeat": True, "repeat_rule": "hourly", "start_date": datetime.datetime(2024, 5, 1)}, today)


# ------------------------------------------------------------ notifications

@freeze_time("2024-05-10 12:00:00")
def test_notifications_include_open_ended_recurrence(client, db, headers):
    db.actions.insert_one(action_doc(_id="forever", repeat=True, repeat_rule="daily",
                                     start_date=datetime.datetime(2024, 1, 1, 8), end_date=None))
    assert [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))] == ["forever"]


@freeze_time("2024-05-10 12:00:00")
def test_expired_skips_no_longer_hide_actions(client, db, headers):
    db.actions.insert_one(action_doc(_id="a1", start_date=datetime.datetime(2024, 5, 10, 18),
                                     end_date=datetime.datetime(2024, 5, 10, 19)))
    db.reminder_skips.insert_one({"_id": "n", "user_id": "u1", "action_id": "a1", "mode": 1,
                                 "expire_at": datetime.datetime(2024, 5, 9, 23, 59)})
    assert [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))] == ["a1"]


@freeze_time("2024-05-10 23:30:00")  # UTC; already May 11 in Madrid
def test_notifications_use_the_user_timezone(client, db, headers):
    db.actions.insert_many([
        action_doc(_id="may10", start_date=datetime.datetime(2024, 5, 10, 9), end_date=datetime.datetime(2024, 5, 10, 10)),
        action_doc(_id="may11", start_date=datetime.datetime(2024, 5, 11, 9), end_date=datetime.datetime(2024, 5, 11, 10)),
    ])
    utc = [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))]
    madrid = [a["_id"] for a in body(client.get("/users/u1/notifications",
                                                 headers={**headers, "X-Timezone": "Europe/Madrid"}))]
    assert utc == ["may10"] and madrid == ["may11"]


@freeze_time("2024-05-10 23:30:00")
def test_profile_timezone_is_used_without_header(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"timezone": "Europe/Madrid"}})
    db.actions.insert_one(action_doc(_id="may11", start_date=datetime.datetime(2024, 5, 11, 9),
                                     end_date=datetime.datetime(2024, 5, 11, 10)))
    assert [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))] == ["may11"]


@freeze_time("2024-05-10 12:00:00")
def test_pause_expires_at_end_of_users_day_in_utc(client, db, headers):
    db.actions.insert_one(action_doc(end_date=datetime.datetime(2024, 6, 1, 10)))
    client.patch("/users/u1/actions/a1/notifications", headers={**headers, "X-Timezone": "Europe/Madrid"},
                 json={"mode": 1})
    # 23:59:59.999 Madrid (UTC+2 in May) == 21:59:59.999 UTC
    assert db.reminder_skips.find_one({"action_id": "a1"})["expire_at"] == datetime.datetime(2024, 5, 10, 21, 59, 59, 999000)


def test_ttl_index_is_created(client, db, headers):
    client.get("/users/u1/values", headers=headers)
    ttl = [i for i in db.reminder_skips.index_information().values() if "expireAfterSeconds" in i]
    assert ttl and ttl[0]["key"] == [("expire_at", 1)]


# ----------------------------------------------------------------- timezones

def test_resolve_timezone_priority(app):
    with app.test_request_context(headers={"X-Timezone": "Asia/Tokyo"}):
        assert resolve_timezone({"timezone": "Europe/Madrid"}) == ZoneInfo("Asia/Tokyo")
    with app.test_request_context(headers={"X-Timezone": "Not/AZone"}):
        assert resolve_timezone({"timezone": "Europe/Madrid"}) == ZoneInfo("Europe/Madrid")
        assert resolve_timezone({"timezone": "bogus"}) == ZoneInfo("UTC")
    with app.app_context():
        assert resolve_timezone(None) == ZoneInfo("UTC")


def test_local_to_utc():
    assert local_to_utc(datetime.datetime(2024, 1, 1, 12), ZoneInfo("Europe/Madrid")) == datetime.datetime(2024, 1, 1, 11)


def test_user_timezone_is_validated(client, headers, db):
    assert client.patch("/users/u1", headers=headers, json={"timezone": "Mars/Base"}).status_code == 400
    assert client.patch("/users/u1", headers=headers, json={"timezone": "Europe/Madrid"}).status_code == 200
    assert db.users.find_one({"_id": "u1"})["timezone"] == "Europe/Madrid"


def test_invalid_default_timezone_fails_config():
    with pytest.raises(config.ConfigError, match="DEFAULT_TIMEZONE"):
        config.load_config({"DEV_MODE": "true", "DEFAULT_TIMEZONE": "Nowhere/Land"})


# ----------------------------------------------------------------- validation

@pytest.mark.parametrize("payload", [
    {"title": "X", "weight": 6, "color": "#fff"},
    {"title": "X", "weight": 0, "color": "#fff"},
    {"title": "X", "weight": 3, "color": "red"},
    {"title": "   ", "weight": 3, "color": "#fff"},
])
def test_value_validation(client, headers, payload):
    assert client.post("/users/u1/values", headers=headers, json=payload).status_code == 400


def test_value_title_uniqueness_is_case_insensitive(client, db, headers):
    db.values.insert_one(value_doc(title="Family"))
    assert client.post("/users/u1/values", headers=headers,
                       json={"title": "family", "weight": 3, "color": "#fff"}).status_code == 400
    db.values.insert_one(value_doc(_id="v2", title="Health"))
    assert client.patch("/users/u1/values/v2", headers=headers, json={"title": "FAMILY"}).status_code == 400
    assert client.patch("/users/u1/values/v1", headers=headers, json={"title": "Family"}).status_code == 200


def test_value_title_regex_chars_are_literal(client, db, headers):
    db.values.insert_one(value_doc(title="A.B"))
    assert client.post("/users/u1/values", headers=headers,
                       json={"title": "AxB", "weight": 3, "color": "#fff"}).status_code == 200


@pytest.mark.parametrize("payload", [
    {"title": "", "weight": 3},
    {"title": "t", "weight": 9},
    {"title": "t", "weight": 3, "min": "x" * 2001},
])
def test_goal_validation(client, db, headers, payload):
    db.values.insert_one(value_doc())
    assert client.post("/users/u1/goals", headers=headers, json={"value_id": "v1", **payload}).status_code == 400


@pytest.mark.parametrize("payload", [
    {"type": "huge"},
    {"repeat": True},  # no rule
    {"repeat": True, "repeat_rule": "daily", "start_date": "2024-05-10T09:00:00", "end_date": "2024-05-01T09:00:00"},
    {"summary": ""},
])
def test_action_validation(client, db, headers, payload):
    db.goals.insert_one(goal_doc())
    base = {"goal_id": "g1", "summary": "s", "type": "min"}
    assert client.post("/users/u1/actions", headers=headers, json={**base, **payload}).status_code == 400


def test_one_off_action_end_before_start_is_allowed(client, db, headers):
    """The FE currently sends end < start for one-off reminders (see FE-01); end is ignored then."""
    db.goals.insert_one(goal_doc())
    resp = client.post("/users/u1/actions", headers=headers, json={
        "goal_id": "g1", "summary": "s", "type": "min",
        "start_date": "2024-05-10T10:30:00", "end_date": "2024-05-10T08:00:00"})
    assert resp.status_code == 200


def test_action_update_validates_resulting_schedule(client, db, headers):
    db.actions.insert_one(action_doc())
    assert client.patch("/users/u1/actions/a1", headers=headers, json={"repeat": True}).status_code == 400
    assert db.actions.find_one({"_id": "a1"})["repeat"] is False
    assert client.patch("/users/u1/actions/a1", headers=headers, json={"summary": "only text"}).status_code == 200


def test_action_update_rejects_reversed_dates(client, db, headers):
    db.actions.insert_one(action_doc(repeat=True, repeat_rule="daily"))
    resp = client.patch("/users/u1/actions/a1", headers=headers, json={
        "repeat": True, "start_date": "2024-05-10T09:00:00", "end_date": "2024-05-01T09:00:00"})
    assert resp.status_code == 400


def test_action_update_missing_is_404(client, headers):
    assert client.patch("/users/u1/actions/none", headers=headers, json={"summary": "x"}).status_code == 404


def test_blank_gender_and_age_are_stored_as_null(client, db, headers):
    client.patch("/users/u1", headers=headers, json={"gender": "", "age_range": ""})
    stored = db.users.find_one({"_id": "u1"})
    assert stored["gender"] is None and stored["age_range"] is None


@pytest.mark.parametrize("payload", [{"gender": "robot"}, {"age_range": "99+"}, {"email": "nope"}, {"name": ""}])
def test_user_update_validation(client, headers, payload):
    assert client.patch("/users/u1", headers=headers, json=payload).status_code == 400


SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "N", "email": "new@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "payload"}


@pytest.fixture
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


@pytest.mark.parametrize("override, message", [
    ({"password": "short"}, "at least 8"),
    ({"password": "é" * 257}, "too long"),   # B-023: 256 characters, any script
])
def test_password_policy(client, db, captcha_ok, override, message):
    resp = client.post("/users", json={**SIGNUP, **override})
    assert resp.status_code == 400 and message in body(resp)["message"]


def test_signup_rejects_invalid_email(client, db, captcha_ok):
    assert client.post("/users", json={**SIGNUP, "email": "not-an-email"}).status_code == 400


def test_login_with_over_long_password_is_401(client, user):
    import base64
    raw = base64.b64encode(("user@example.com:" + "x" * 100).encode()).decode()
    assert client.post("/auth/login", headers={"Authorization": f"Basic {raw}"}).status_code == 401


# ---------------------------------------------------------- token issuer

def test_token_with_wrong_issuer_is_rejected(client, user):
    assert client.get("/users/u1/values", headers=auth("u1", iss="someone-else")).status_code == 401


# ----------------------------------------------------------------------- CORS

def test_cors_allows_configured_origin_only(client):
    ok = client.get("/ping", headers={"Origin": "http://localhost:3000"})
    bad = client.get("/ping", headers={"Origin": "https://evil.example"})
    assert ok.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"
    assert "Access-Control-Allow-Origin" not in bad.headers


def test_cors_headers_on_error_and_rate_limit_responses(db):
    app = create_app({"TESTING": True, "RATELIMIT_ENABLED": True})
    c = app.test_client()
    for _ in range(11):
        resp = c.post("/auth/login", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 429
    assert resp.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert "Retry-After" in resp.headers.get("Access-Control-Expose-Headers", "")


@pytest.mark.parametrize("raw, expected", [
    ("https://a.com, https://b.com", ["https://a.com", "https://b.com"]),
    ("*", "*"), ("", "*"), (["https://a.com"], ["https://a.com"]),
])
def test_cors_origin_parsing(raw, expected):
    assert config._parse_origins(raw) == expected


def test_wildcard_cors_is_rejected_in_production():
    with pytest.raises(config.ConfigError, match="CORS_ORIGINS"):
        config.load_config({"SECRET_KEY": "x" * 40, "CORS_ORIGINS": "*"})


def test_wildcard_cors_only_warns_in_dev(caplog):
    with caplog.at_level(logging.WARNING):
        config.load_config({"DEV_MODE": "true", "CORS_ORIGINS": "*"})
    assert "dev mode only" in caplog.text
