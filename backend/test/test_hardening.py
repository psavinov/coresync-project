"""Tests for the High-severity fixes: error handling, rate limiting, account
takeover protection, ownership checks and cascades (BE-05/06/08/09/12/14/15/25)."""
import datetime
import logging
import types
from unittest import mock

import pytest
from pymongo.errors import DuplicateKeyError, OperationFailure

import auth.auth_controller as auth_controller
import controller.user_controller as user_controller
from app_factory import create_app
from conftest import auth, insert_user
from db.indexes import INITIAL_INDEXES, missing_indexes, verify_indexes
from helpers import action_doc, body, goal_doc, value_doc
from util.rate_limit import RateLimiter
from util.users import find_user_by_email


# ------------------------------------------------------------ error handling

def test_unknown_route_is_json_404(client):
    resp = client.get("/nope")
    assert resp.status_code == 404
    assert resp.is_json and body(resp)["error"] == "Not Found"


def test_non_json_body_is_400(client, headers):
    resp = client.post("/users/u1/values", headers={**headers, "Content-Type": "text/plain"}, data="x")
    assert resp.status_code == 400
    assert "JSON object" in body(resp)["message"]


def test_validation_error_is_400_without_echoing_input(client, headers):
    resp = client.post("/users/u1/values", headers=headers, json={"title": "secret-ish", "weight": "heavy"})
    assert resp.status_code == 400
    msg = body(resp)["message"]
    assert "weight" in msg and "secret-ish" not in msg


def test_unexpected_error_is_generic_500(client, headers, caplog):
    with mock.patch("controller.value_controller.get_db", side_effect=RuntimeError("db password=hunter2")):
        with caplog.at_level(logging.ERROR):
            resp = client.get("/users/u1/values", headers=headers)
    assert resp.status_code == 500
    assert "hunter2" not in resp.get_data(as_text=True)
    assert "Unhandled error" in caplog.text


def test_null_for_required_field_is_400(client, headers):
    assert client.patch("/users/u1", headers=headers, json={"name": None}).status_code == 400


# ------------------------------------------------------------- rate limiting

@pytest.fixture
def limited_client(db):
    app = create_app({"RATELIMIT_ENABLED": True, "TESTING": True})
    return app.test_client()


def test_login_is_rate_limited(limited_client, db):
    insert_user(db)
    statuses = [limited_client.post("/auth/login").status_code for _ in range(11)]
    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429
    last = limited_client.post("/auth/login")
    assert int(last.headers["Retry-After"]) >= 1
    assert body(last)["error"] == "Too Many Requests"


def test_rate_limits_are_per_endpoint(limited_client, db):
    insert_user(db)
    for _ in range(10):
        limited_client.post("/auth/login")
    assert limited_client.post("/auth/refresh").status_code != 429


def test_rate_limit_disabled_by_config(client, db):
    insert_user(db)
    assert all(client.post("/auth/login").status_code == 401 for _ in range(15))


def test_rate_limiter_window_slides():
    now = [0.0]
    limiter = RateLimiter(clock=lambda: now[0])
    assert [limiter.hit("k", 2, 60) for _ in range(3)] == [0, 0, 61]
    now[0] = 59.0
    assert limiter.hit("k", 2, 60) == 2
    now[0] = 60.5
    assert limiter.hit("k", 2, 60) == 0
    assert limiter.hit("other", 2, 60) == 0


def test_rate_limiter_prunes_empty_keys(monkeypatch):
    import util.rate_limit as rl
    monkeypatch.setattr(rl, "MAX_TRACKED_KEYS", 2)
    now = [0.0]
    limiter = RateLimiter(clock=lambda: now[0])
    limiter.hit("a", 1, 1)
    now[0] = 5.0
    limiter.hit("b", 1, 1)  # "a" expired but its deque is only drained when touched
    limiter._hits["a"].clear()
    limiter.hit("c", 1, 1)
    assert "a" not in limiter._hits


@pytest.mark.parametrize("trust_proxy, separate", [(True, True), (False, False)])
def test_rate_limit_key_honours_trust_proxy(db, trust_proxy, separate):
    app = create_app({"RATELIMIT_ENABLED": True, "TESTING": True, "trust_proxy": trust_proxy})
    c = app.test_client()
    for _ in range(10):
        c.post("/auth/login", headers={"X-Forwarded-For": "1.1.1.1"})
    other = c.post("/auth/login", headers={"X-Forwarded-For": "2.2.2.2"}).status_code
    assert (other == 401) is separate


# ------------------------------------------------ auth: tokens and takeover

def test_login_rejects_account_without_password(client, db):
    insert_user(db, password="x")
    db.users.update_one({"_id": "u1"}, {"$set": {"password": None}})
    import base64
    hdr = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:x").decode()}
    assert client.post("/auth/login", headers=hdr).status_code == 401


def test_issued_tokens_have_iat_version_and_session(client, db, user):
    import base64
    import jwt
    from conftest import SECRET
    basic = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
    token = body(client.post("/auth/login", headers=basic))["token"]
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], audience="coresync-api")
    assert {"iat", "exp", "sub", "ver", "iss", "sid", "auth_time"} <= set(claims)


def test_token_with_stale_version_is_revoked(client, db):
    insert_user(db, token_version=3)
    resp = client.get("/users/u1/values", headers=auth("u1", ver=2))
    assert resp.status_code == 401
    assert "revoked" in body(resp)["message"]
    assert client.get("/users/u1/values", headers=auth("u1", ver=3)).status_code == 200


def _google(email="user@example.com", verified=True):
    return mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                             return_value={"sub": "g-1", "email": email, "email_verified": verified})


def test_google_takeover_revokes_unverified_password_and_sessions(client, db):
    insert_user(db, email_verified=False)
    attacker_headers = auth("u1")
    with _google():
        assert client.post("/auth/google", json={"credential": "c"}).status_code == 200
    stored = db.users.find_one({"_id": "u1"})
    assert stored["password"] is None
    assert stored["email_verified"] is True and stored["token_version"] == 1
    assert client.get("/users/u1/values", headers=attacker_headers).status_code == 401


def test_google_login_keeps_password_of_verified_account(client, db):
    original = insert_user(db, email_verified=True)
    with _google():
        client.post("/auth/google", json={"credential": "c"})
    stored = db.users.find_one({"_id": "u1"})
    assert stored["password"] == original["password"]
    assert stored.get("token_version", 0) == 0


def test_google_login_requires_credential(client, user):
    assert client.post("/auth/google", json={}).status_code == 400


def test_google_login_matches_legacy_mixed_case_email(client, db):
    insert_user(db, email="Legacy@Example.com", email_verified=True)
    with _google(email="legacy@example.com"):
        assert client.post("/auth/google", json={"credential": "c"}).status_code == 200


def test_find_user_by_email_handles_legacy_and_regex_chars(app, db):
    insert_user(db, email="A.B+tag@Example.com")
    insert_user(db, user_id="u2", email="aXb+tag@example.com")
    with app.app_context():
        assert find_user_by_email("a.b+tag@example.com")["_id"] == "u1"
        assert find_user_by_email(None) is None
        assert find_user_by_email("  ") is None


def test_find_user_by_email_never_queries_with_an_over_long_address(app, db, monkeypatch):
    """SR-24: a 40 000-character "email" made Mongo refuse the case-insensitive $regex (pattern too long) → 500 on
    /auth/forgot. Nothing longer than an address can be (254) is looked up; a 254-character address still is."""
    import util.users as users

    class Users:
        def find_one(self, query):
            pattern = (query.get("email") or {}).get("$regex", "") if isinstance(query.get("email"), dict) else ""
            assert len(pattern) < 32_000, "regex too long for Mongo"
            return db.users.find_one(query)

    monkeypatch.setattr(users, "get_db", lambda: type("Db", (), {"users": Users()})())
    longest = "a" * 64 + "@" + "b" * 185 + ".com"
    insert_user(db, email=longest)
    with app.app_context():
        assert len(longest) == 254 and find_user_by_email(longest.upper())["_id"] == "u1"
        assert find_user_by_email("a" * 40_000) is None
        assert find_user_by_email(longest + "x") is None


# ------------------------------------------------------------------- signup

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "N", "email": "  New@Example.COM ", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "payload"}


@pytest.fixture
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


def test_signup_normalises_email_and_ignores_protected_fields(client, db, captcha_ok):
    data = body(client.post("/users", json={**SIGNUP, "_id": "chosen", "token": "x", "email_verified": True,
                                            "token_version": 99, "create_date": "2000-01-01T00:00:00"}))
    stored = db.users.find_one({"_id": data["_id"]})
    assert data["_id"] != "chosen"
    assert stored["email"] == "new@example.com"
    assert stored["email_verified"] is False and stored["token_version"] == 0
    assert stored["create_date"].year > 2000
    assert "token" not in stored


@pytest.mark.parametrize("override, message", [
    ({"password": ""}, "Password is required."),
    ({"password": None}, "Password is required."),
    ({"agreed_with_terms": False}, "You must agree with terms and conditions."),
])
def test_signup_rejects_invalid_input(client, db, captcha_ok, override, message):
    resp = client.post("/users", json={**SIGNUP, **override})
    assert resp.status_code == 400 and body(resp)["message"] == message


def test_signup_duplicate_key_race_is_400(client, db, captcha_ok):
    with mock.patch.object(type(db.users), "insert_one", side_effect=DuplicateKeyError("dup")):
        assert client.post("/users", json=dict(SIGNUP)).status_code == 400


# --------------------------------------------------------------- user update

def test_changing_email_waits_for_confirmation(client, db, headers):
    """B-018: the address doesn't switch (or lose its verification) until the new one is confirmed."""
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True}})
    client.patch("/users/u1", headers=headers, json={"email": "Fresh@Example.com"})
    stored = db.users.find_one({"_id": "u1"})
    assert stored["email"] == "user@example.com" and stored["email_verified"] is True
    assert stored["pending_email"] == "fresh@example.com"


def test_resending_same_email_keeps_verification(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True}})
    client.patch("/users/u1", headers=headers, json={"email": "USER@example.com"})
    assert db.users.find_one({"_id": "u1"})["email_verified"] is True


def test_email_change_duplicate_key_race_is_400(client, db, headers, outbox):
    """The unique email index can still fire when the change is confirmed (B-018: that's where the switch is)."""
    from test_email_change import link_token
    client.patch("/users/u1", headers=headers, json={"email": "race@example.com"})
    token = link_token(outbox, "race@example.com", "confirm-email")
    with mock.patch.object(type(db.users), "update_one", side_effect=DuplicateKeyError("dup")):
        assert client.post("/auth/email-change/confirm", json={"token": token}).status_code == 400


# ------------------------------------------------------ goals: integrity/cascade

def test_child_goal_parent_must_exist(client, db, headers):
    db.values.insert_one(value_doc())
    resp = client.post("/users/u1/goals", headers=headers,
                       json={"value_id": "v1", "title": "t", "weight": 1, "parent_goal_id": "missing"})
    assert resp.status_code == 404


def test_child_goal_must_share_parent_value(client, db, headers):
    db.values.insert_many([value_doc(), value_doc(_id="v2")])
    db.goals.insert_one(goal_doc(value_id="v2"))
    resp = client.post("/users/u1/goals", headers=headers,
                       json={"value_id": "v1", "title": "t", "weight": 1, "parent_goal_id": "g1"})
    assert resp.status_code == 400


def test_create_goal_ignores_client_id(client, db, headers):
    db.values.insert_one(value_doc())
    data = body(client.post("/users/u1/goals", headers=headers,
                            json={"_id": "mine", "value_id": "v1", "title": "t", "weight": 1}))
    assert data["_id"] != "mine"


def test_cascade_is_scoped_and_cycle_safe(client, db, headers, other_user):
    db.goals.insert_many([
        goal_doc(_id="g1", parent_goal_id="g2"), goal_doc(_id="g2", parent_goal_id="g1"),  # corrupt cycle
        goal_doc("u2", "foreign", parent_goal_id="g1"),
    ])
    resp = client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True, "update_children": True})
    assert resp.status_code == 200
    assert db.goals.find_one({"_id": "g2"})["achieved"] is True
    assert db.goals.find_one({"_id": "foreign"})["achieved"] is False


def test_cascade_only_when_achieved_changes(client, db, headers):
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1", weight=1)])
    client.patch("/users/u1/goals/g1", headers=headers, json={"weight": 5, "update_children": True})
    assert db.goals.find_one({"_id": "g2"})["weight"] == 1


# ------------------------------------------------------- actions & notifications

def test_create_action_takes_value_from_goal(client, db, headers):
    db.goals.insert_one(goal_doc(value_id="v7"))
    data = body(client.post("/users/u1/actions", headers=headers,
                            json={"goal_id": "g1", "summary": "s", "type": "min"}))
    assert data["value_id"] == "v7"


def test_create_action_rejects_mismatched_value(client, db, headers):
    db.goals.insert_one(goal_doc(value_id="v7"))
    resp = client.post("/users/u1/actions", headers=headers,
                       json={"goal_id": "g1", "value_id": "v1", "summary": "s", "type": "min"})
    assert resp.status_code == 400


def test_create_action_for_foreign_goal_404(client, db, headers, other_user):
    db.goals.insert_one(goal_doc("u2", "g9"))
    resp = client.post("/users/u1/actions", headers=headers, json={"goal_id": "g9", "summary": "s", "type": "min"})
    assert resp.status_code == 404


@pytest.mark.parametrize("payload", [{"mode": 3}, {"mode": "1"}, {}])
def test_notification_mode_is_validated(client, db, headers, payload):
    db.actions.insert_one(action_doc())
    assert client.patch("/users/u1/actions/a1/notifications", headers=headers, json=payload).status_code == 400


def test_stop_notification_without_dates_never_expires(client, db, headers):
    db.actions.insert_one(action_doc(start_date=None, end_date=None))
    client.patch("/users/u1/actions/a1/notifications", headers=headers, json={"mode": 2})
    assert db.reminder_skips.find_one({"action_id": "a1"})["expire_at"].year == 9999


def test_deleting_action_removes_its_notifications(client, db, headers):
    db.actions.insert_one(action_doc())
    db.reminder_skips.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 1,
                                 "expire_at": datetime.datetime(2030, 1, 1)})
    client.delete("/users/u1/actions/a1", headers=headers)
    assert db.reminder_skips.count_documents({}) == 0


def test_deleting_value_removes_its_actions(client, db, headers):
    db.values.insert_one(value_doc())
    db.actions.insert_one(action_doc())
    db.reminder_skips.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 1,
                                 "expire_at": datetime.datetime(2030, 1, 1)})
    assert client.delete("/users/u1/values/v1", headers=headers).status_code == 200
    assert db.actions.count_documents({}) == 0 and db.reminder_skips.count_documents({}) == 0


# --------------------------------------------------------------- indexes

def test_initial_migration_creates_unique_email(db):
    # the db fixture already ran `migrations upgrade`
    db.users.insert_one({"_id": "a", "email": "x@example.com"})
    with pytest.raises(DuplicateKeyError):
        db.users.insert_one({"_id": "b", "email": "x@example.com"})


def test_initial_migration_is_idempotent_and_reversible(db):
    import importlib
    m = importlib.import_module("migrations.versions.0001_initial_indexes")
    m.up(db)                                   # second run: no error, no duplicates
    assert missing_indexes(db) == []
    m.down(db)
    assert len(missing_indexes(db, INITIAL_INDEXES)) == len(INITIAL_INDEXES)


def test_verify_indexes_logs_missing(caplog):
    import mongomock
    empty = mongomock.MongoClient().get_database("empty")
    with caplog.at_level(logging.WARNING):
        verify_indexes(empty)
    assert "Missing index on users" in caplog.text


def test_verify_indexes_never_raises(caplog):
    broken = mock.MagicMock()
    broken.__getitem__.side_effect = OperationFailure("down")
    with caplog.at_level(logging.ERROR):
        verify_indexes(broken)
    assert "Could not verify indexes" in caplog.text


def test_get_db_prepares_database_once(app, db):
    from db import connection
    with app.app_context(), mock.patch.object(connection, "prepare_database") as prepare:
        first = connection.get_db()
        second = connection.get_db()
    assert first is second
    prepare.assert_called_once()


def test_dev_mode_applies_migrations_automatically(caplog):
    import mongomock
    from db import connection
    fresh = mongomock.MongoClient().get_database("fresh")
    dev_app = types.SimpleNamespace(config={"dev_mode": True})
    with caplog.at_level(logging.INFO):
        connection.prepare_database(dev_app, fresh)
    assert fresh.schema_migrations.find_one({"_id": "0001_initial_indexes"})
    assert "Missing index" not in caplog.text


def test_non_dev_mode_only_verifies(caplog):
    import mongomock
    from db import connection
    fresh = mongomock.MongoClient().get_database("fresh2")
    with caplog.at_level(logging.WARNING):
        connection.prepare_database(types.SimpleNamespace(config={"dev_mode": False}), fresh)
    assert fresh.schema_migrations.count_documents({}) == 0
    assert "Missing index" in caplog.text


def test_get_db_is_per_app(db):
    from db import connection
    other = create_app({"TESTING": True})
    with other.app_context():
        assert connection.get_db() is connection.get_db(other)
    assert connection.EXTENSION_KEY in other.extensions


def test_set_db_injects_database(db):
    from db import connection
    other = create_app({"TESTING": True})
    connection.set_db(other, "sentinel")
    assert connection.get_db(other) == "sentinel"


# ------------------------------------------------- shared (Redis) rate limits (I-12.05)

def test_redis_limiter_is_shared_between_workers():
    import fakeredis
    from util.rate_limit import RedisRateLimiter
    server = fakeredis.FakeServer()
    clock = [1000.0]
    worker_a = RedisRateLimiter(fakeredis.FakeRedis(server=server), clock=lambda: clock[0])
    worker_b = RedisRateLimiter(fakeredis.FakeRedis(server=server), clock=lambda: clock[0])
    key = ("login", "1.2.3.4")
    assert [worker_a.hit(key, 3, 60), worker_b.hit(key, 3, 60), worker_a.hit(key, 3, 60)] == [0, 0, 0]
    retry = worker_b.hit(key, 3, 60)
    assert 1 <= retry <= 61
    clock[0] += 61                       # window slides for both workers
    assert worker_a.hit(key, 3, 60) == 0


def test_redis_limiter_rejected_hits_do_not_extend_the_window():
    import fakeredis
    from util.rate_limit import RedisRateLimiter
    clock = [0.0]
    limiter = RedisRateLimiter(fakeredis.FakeRedis(), clock=lambda: clock[0])
    assert limiter.hit(("k",), 1, 10) == 0
    for _ in range(5):
        assert limiter.hit(("k",), 1, 10) > 0
    clock[0] = 10.5
    assert limiter.hit(("k",), 1, 10) == 0


def test_redis_limiter_fails_open(caplog):
    from util.rate_limit import RedisRateLimiter

    class Down:
        def pipeline(self):
            raise ConnectionError("redis down")

    with caplog.at_level(logging.WARNING):
        assert RedisRateLimiter(Down()).hit(("k",), 1, 10) == 0
    assert "allowing request" in caplog.text


def test_app_uses_redis_limiter_when_configured(db, monkeypatch):
    import fakeredis
    import redis
    from util.rate_limit import EXTENSION_KEY, RedisRateLimiter
    monkeypatch.setattr(redis.Redis, "from_url", staticmethod(lambda *a, **k: fakeredis.FakeRedis()))
    app = create_app({"RATELIMIT_ENABLED": True, "TESTING": True, "redis_url": "redis://example:6379/0"})
    assert isinstance(app.extensions[EXTENSION_KEY], RedisRateLimiter)
    insert_user(db)
    client = app.test_client()
    statuses = [client.post("/auth/login").status_code for _ in range(11)]
    assert statuses[10] == 429


# ------------------------------------------------ found by the ZAP scan (I-13.16)

@pytest.mark.parametrize("email", [5, ["a@b.c"], {"$ne": None}, "a@b.c\u0000", None, "", "a" * 100_000])
def test_forgot_password_with_a_malformed_email_is_not_a_500(client, db, outbox, email):
    resp = client.post("/auth/forgot", json={"email": email})
    assert resp.status_code == 200 and body(resp)["sent"] is True
    assert outbox == []


@pytest.mark.parametrize("email", ["a\u0000@b.c", "a@b\u0007.c", "a@b.c\u007f"])
def test_control_characters_are_not_valid_in_an_email(client, db, headers, email):
    assert client.patch("/users/u1", headers=headers, json={"email": email}).status_code == 400


def test_admin_denials_are_json(client, db, headers):
    for path in ("/api/v1/admin/errors", "/api/v1/admin/errors/x", "/api/v1/admin/csp-reports"):
        resp = client.get(path, headers=headers)
        assert resp.status_code == 403 and resp.mimetype == "application/json", path


@pytest.mark.parametrize("title", ["\u0000", "a\u0000b", "tab\there", "bell\u0007"])
def test_control_characters_in_titles_are_400_not_500(client, db, headers, title):
    """A NUL byte broke the case-insensitive title lookup (Mongo $regex) with a 500 (ZAP, I-13.16)."""
    db.values.insert_one(value_doc())
    assert client.post("/users/u1/values", headers=headers, json={"title": title, "weight": 1}).status_code == 400
    assert client.patch("/users/u1/values/v1", headers=headers, json={"title": title}).status_code == 400


def test_multiline_text_keeps_newlines_but_not_nul():
    from pydantic import TypeAdapter, ValidationError
    from db.model.types import LongText
    assert TypeAdapter(LongText).validate_python("line 1\nline 2\ttab") == "line 1\nline 2\ttab"
    with pytest.raises(ValidationError):
        TypeAdapter(LongText).validate_python("a\u0000b")


# ------------------------------------------------ B-019: per-account login throttle

def _basic(email, password):
    import base64
    return {"Authorization": "Basic " + base64.b64encode(f"{email}:{password}".encode()).decode()}


def _login_from(c, ip, email="user@example.com", password="wrong"):
    return c.post("/auth/login", headers=_basic(email, password), environ_base={"REMOTE_ADDR": ip})


@pytest.mark.parametrize("redis_backed", [False, True])
def test_failed_logins_for_one_account_are_limited_across_ips(db, monkeypatch, redis_backed):
    import auth.auth_controller as ac
    from util.rate_limit import FailureThrottle
    monkeypatch.setattr(ac, "LOGIN_ACCOUNT_THROTTLE", FailureThrottle("login_account", limit=3, per_seconds=900))
    config = {"RATELIMIT_ENABLED": True, "TESTING": True}
    if redis_backed:
        import fakeredis
        import redis
        monkeypatch.setattr(redis.Redis, "from_url", staticmethod(lambda *a, **k: fakeredis.FakeRedis()))
        config["redis_url"] = "redis://example:6379/0"
    insert_user(db, password="Correct-horse-1")
    c = create_app(config).test_client()

    assert [_login_from(c, f"10.0.0.{i}").status_code for i in range(3)] == [401] * 3
    blocked = _login_from(c, "10.0.0.99", email="  USER@example.com ")
    assert blocked.status_code == 429 and body(blocked)["code"] == "RATE_LIMITED"
    assert int(blocked.headers["Retry-After"]) >= 1
    # Even the right password waits until the window passes (otherwise the brake is useless).
    assert _login_from(c, "10.0.0.100", password="Correct-horse-1").status_code == 429
    # Other accounts (and unknown emails) are unaffected.
    assert _login_from(c, "10.0.0.101", email="other@example.com").status_code == 401


def test_account_throttle_window_passes_and_success_resets(app, client, db, monkeypatch):
    import auth.auth_controller as ac
    from util.rate_limit import EXTENSION_KEY, FailureThrottle, RateLimiter
    monkeypatch.setattr(ac, "LOGIN_ACCOUNT_THROTTLE", FailureThrottle("login_account", limit=2, per_seconds=900))
    insert_user(db, password="Correct-horse-1")
    now = [0.0]
    monkeypatch.setitem(app.config, "RATELIMIT_ENABLED", True)
    monkeypatch.setitem(app.extensions, EXTENSION_KEY, RateLimiter(clock=lambda: now[0]))
    c = client

    _login_from(c, "10.0.0.1")
    assert _login_from(c, "10.0.0.2", password="Correct-horse-1").status_code == 200   # clears the count
    _login_from(c, "10.0.0.3")
    assert _login_from(c, "10.0.0.4").status_code == 401   # 1 failure since the success, not 2
    assert _login_from(c, "10.0.0.5").status_code == 429
    now[0] = 901.0
    assert _login_from(c, "10.0.0.6", password="Correct-horse-1").status_code == 200


def test_failure_throttle_is_off_when_rate_limiting_is_disabled(client, db):
    insert_user(db)
    assert all(_login_from(client, f"10.0.1.{i}").status_code == 401 for i in range(25))


def test_rate_limiter_blocked_does_not_record():
    limiter = RateLimiter(clock=lambda: 0.0)
    assert limiter.blocked("k", 1, 60) == 0
    assert limiter.blocked("k", 1, 60) == 0
    limiter.hit("k", 1, 60)
    assert limiter.blocked("k", 1, 60) == 61
    limiter.reset("k")
    assert limiter.blocked("k", 1, 60) == 0
