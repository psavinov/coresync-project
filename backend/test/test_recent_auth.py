"""Recent-authentication requirement (I-07.08)."""
import base64
import datetime
import json
import time

import jwt
from flask import g

from conftest import SECRET, auth
from helpers import body

CSRF = {"X-CoreSync-Client": "web"}
from decorator.recent_auth import is_recent, requires_recent_auth


@requires_recent_auth(minutes=15)
def sensitive():
    return {"ok": True, "user": g.current_user["_id"]}


def call(app, headers):
    with app.test_request_context(headers=headers):
        result = sensitive()
    if isinstance(result, tuple):
        return json.loads(result[0]), result[1]
    return result, 200


def test_a_fresh_login_passes(app, db, user):
    assert call(app, auth("u1", auth_time=int(time.time()) - 60)) == ({"ok": True, "user": "u1"}, 200)


def test_an_old_login_or_a_token_without_auth_time_needs_reauth(app, db, user):
    for headers in (auth("u1", auth_time=int(time.time()) - 16 * 60), auth("u1", auth_time=None)):
        payload, status = call(app, headers)
        assert status == 401 and payload["code"] == "REAUTH_REQUIRED" and payload["max_age_minutes"] == 15


def test_a_missing_or_bad_token_is_plain_unauthorized(app, db, user):
    payload, status = call(app, {})
    assert status == 401 and payload["code"] == "UNAUTHORIZED"


def test_is_recent_rejects_bad_claims_and_far_future_times():
    now = 1_000_000
    assert is_recent({"auth_time": now - 14 * 60}, 15, now)
    assert not is_recent({"auth_time": now - 15 * 60 - 1}, 15, now)
    assert not is_recent({"auth_time": now + 3600}, 15, now)
    assert not is_recent({"auth_time": True}, 15, now) and not is_recent({"auth_time": "1"}, 15, now)


def test_refreshing_keeps_the_login_time_so_it_cannot_satisfy_reauth(app, client, db, user):
    basic = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
    first = body(client.post("/auth/login", headers=basic))["token"]
    assert call(app, {"Authorization": f"Bearer {first}"})[1] == 200
    # Twenty minutes later the session is still valid, but the login is no longer recent.
    old = datetime.datetime.utcnow() - datetime.timedelta(minutes=20)
    db.sessions.update_many({}, {"$set": {"created_at": old}})
    refreshed = body(client.post("/auth/refresh", headers=CSRF))["token"]
    claims = jwt.decode(refreshed, SECRET, algorithms=["HS256"], audience="coresync-api")
    assert claims["auth_time"] == int(old.replace(tzinfo=datetime.timezone.utc).timestamp())
    payload, status = call(app, {"Authorization": f"Bearer {refreshed}"})
    assert status == 401 and payload["code"] == "REAUTH_REQUIRED"
