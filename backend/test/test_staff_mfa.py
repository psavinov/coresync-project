"""MFA required for staff (I-13.05): admin and moderator endpoints need two-step verification on the account and a
session that passed it."""
import pytest
from flask import Blueprint

from app_factory import create_app
from auth import totp
from conftest import auth, insert_user
from decorator.returns_json import returns_json
from rbac.admin import admin_required
from rbac.assignments import grant

API = "/api/v1/admin/features"

bp = Blueprint("mod_probe", __name__)


@bp.route("/api/v1/admin/_probe/moderation", methods=["GET"])
@returns_json
@admin_required("moderation.access")
def moderation_probe():
    return '{"ok": true}'


PROBE_APP = create_app({"TESTING": True})
PROBE_APP.register_blueprint(bp)


@pytest.fixture
def staff(db):
    insert_user(db, user_id="s1", email="s1@example.com", email_verified=True)
    grant(db, "s1", "admin", granted_by="t")


def test_staff_without_mfa_get_mfa_required_enrol(client, db, staff):
    res = client.get(API, headers=auth("s1", mfa=True))           # even a token claiming mfa: the account has none
    assert res.status_code == 401
    data = res.get_json()
    assert (data["code"], data["reason"]) == ("MFA_REQUIRED", "enrol")
    assert db.audit_log.count_documents({"action": "admin.call"}) == 0


def test_enrolled_staff_need_a_session_that_passed_the_code(client, db, staff):
    db.users.update_one({"_id": "s1"}, {"$set": {"mfa": {"enabled": True}}})
    res = client.get(API, headers=auth("s1"))                       # password-only session
    assert (res.status_code, res.get_json()["reason"]) == (401, "login")
    assert client.get(API, headers=auth("s1", mfa=True)).status_code == 200


def test_non_staff_still_get_403_not_an_mfa_prompt(client, user, headers):
    assert client.get(API, headers=headers).status_code == 403


def test_moderation_endpoints_too(db, staff):
    from db import connection
    PROBE_APP.extensions.pop(connection.EXTENSION_KEY, None)
    client = PROBE_APP.test_client()
    insert_user(db, user_id="m1", email="m1@example.com", email_verified=True)
    grant(db, "m1", "moderator", granted_by="t")
    assert client.get("/api/v1/admin/_probe/moderation", headers=auth("m1")).get_json()["code"] == "MFA_REQUIRED"
    db.users.update_one({"_id": "m1"}, {"$set": {"mfa": {"enabled": True}}})
    assert client.get("/api/v1/admin/_probe/moderation", headers=auth("m1", mfa=True)).status_code == 200
    PROBE_APP.extensions.pop(connection.EXTENSION_KEY, None)


def _enrol(client, db, user_id, headers):
    secret = client.post(f"/users/{user_id}/mfa/setup", headers=headers).get_json()["secret"]
    res = client.post(f"/users/{user_id}/mfa/enable", headers=headers, json={"code": totp.hotp(secret, totp.step_at())})
    assert res.status_code == 200, res.get_json()
    return secret


def _token(res):
    return res.get_json()["token"]


def test_end_to_end_login_with_code_then_refresh_keeps_mfa(client, db):
    import base64
    insert_user(db, user_id="s2", email="s2@example.com", email_verified=True)
    grant(db, "s2", "admin", granted_by="t")
    secret = _enrol(client, db, "s2", auth("s2"))
    db.users.update_one({"_id": "s2"}, {"$set": {"mfa.last_step": 0}})
    basic = "Basic " + base64.b64encode(b"s2@example.com:secret123").decode()
    step1 = client.post("/auth/login", headers={"Authorization": basic, "X-CoreSync-Client": "web"})
    assert step1.get_json()["mfa_required"] is True
    step2 = client.post("/auth/mfa", headers={"X-CoreSync-Client": "web"},
                        json={"mfa_token": step1.get_json()["mfa_token"], "code": totp.hotp(secret, totp.step_at())})
    assert step2.status_code == 200, step2.get_json()
    token = _token(step2)
    assert client.get(API, headers={"Authorization": f"Bearer {token}"}).status_code == 200
    refreshed = client.post("/auth/refresh", headers={"X-CoreSync-Client": "web"})
    assert refreshed.status_code == 200
    assert client.get(API, headers={"Authorization": f"Bearer {_token(refreshed)}"}).status_code == 200


def test_reauth_with_a_code_upgrades_a_password_only_session(client, db):
    import base64
    insert_user(db, user_id="s3", email="s3@example.com", email_verified=True)
    grant(db, "s3", "admin", granted_by="t")
    basic = "Basic " + base64.b64encode(b"s3@example.com:secret123").decode()
    login = client.post("/auth/login", headers={"Authorization": basic, "X-CoreSync-Client": "web"})
    headers = {"Authorization": f"Bearer {_token(login)}", "X-CoreSync-Client": "web"}
    secret = _enrol(client, db, "s3", headers)                     # enrolled after logging in: session has no mfa
    assert client.get(API, headers=headers).get_json()["reason"] == "login"
    db.users.update_one({"_id": "s3"}, {"$set": {"mfa.last_step": 0}})
    res = client.post("/auth/reauth", headers=headers, json={"password": "secret123", "code": totp.hotp(secret, totp.step_at())})
    assert res.status_code == 200, res.get_json()
    assert client.get(API, headers={"Authorization": f"Bearer {_token(res)}"}).status_code == 200


def test_me_entitlements_prompts_staff_to_enrol(client, db, staff, user, headers):
    assert client.get("/me/entitlements", headers=auth("s1")).get_json()["staff_mfa_required"] is True
    assert client.get("/me/entitlements", headers=headers).get_json()["staff_mfa_required"] is False
    db.users.update_one({"_id": "s1"}, {"$set": {"mfa": {"enabled": True}}})
    assert client.get("/me/entitlements", headers=auth("s1")).get_json()["staff_mfa_required"] is False
