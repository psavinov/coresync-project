"""Admin API: features and roles (I-07.09): gate (admin.access, recent login, rate limit, IP allow-list), audit of
every call, registry validation, version bumps, delete rules."""
import time

import pytest

from conftest import APP, auth, insert_user, make_admin
from helpers import body
from rbac.assignments import grant
from rbac.service import entitlements, settings
from util import rate_limit

API = "/api/v1/admin"


@pytest.fixture
def admin(db):
    return make_admin(db)


def calls(db, target):
    return db.audit_log.count_documents({"action": "admin.call", "target_id": target})


# --- gate -----------------------------------------------------------------------------------------------------------

def test_needs_a_token_and_admin_access(client, db, user, headers):
    assert client.get(f"{API}/roles").status_code == 401
    res = client.get(f"{API}/roles", headers=headers)
    assert res.status_code == 403 and res.get_json()["code"] == "FORBIDDEN"
    grant(db, user["_id"], "moderator", granted_by="t")                 # moderation.access is not admin.access
    assert client.get(f"{API}/roles", headers=auth(user["_id"])).status_code == 403
    assert db.audit_log.count_documents({"action": "admin.call"}) == 0   # refused calls aren't admin actions


def test_needs_a_recent_login(client, db, admin):
    old = auth("admin", auth_time=int(time.time()) - 16 * 60, mfa=True)
    res = client.get(f"{API}/features", headers=old)
    assert res.status_code == 401 and res.get_json()["code"] == "REAUTH_REQUIRED"


def test_non_admin_gets_403_not_a_reauth_prompt(client, db, user):
    old = auth(user["_id"], auth_time=int(time.time()) - 16 * 60)
    assert client.get(f"{API}/features", headers=old).status_code == 403


def test_ip_allowlist(client, db, admin, app):
    app.config["admin_ip_allowlist"] = "10.0.0.0/8, 192.0.2.7"
    try:
        assert client.get(f"{API}/features", headers=admin).status_code == 403          # test client is 127.0.0.1
        ok = client.get(f"{API}/features", headers=admin, environ_base={"REMOTE_ADDR": "10.1.2.3"})
        assert ok.status_code == 200
        app.config["admin_ip_allowlist"] = "127.0.0.1"
        assert client.get(f"{API}/features", headers=admin).status_code == 200
    finally:
        app.config.pop("admin_ip_allowlist", None)


def test_stricter_rate_limit_per_admin(client, db, admin, app, monkeypatch):
    monkeypatch.setitem(app.config, "RATELIMIT_ENABLED", True)
    app.extensions[rate_limit.EXTENSION_KEY] = rate_limit.RateLimiter()
    monkeypatch.setattr("rbac.admin.ADMIN_RATE_LIMIT", 3)
    try:
        assert [client.get(f"{API}/features", headers=admin).status_code for _ in range(4)] == [200, 200, 200, 429]
    finally:
        rate_limit.init_rate_limiter(app)


def test_every_call_is_audited_including_reads(client, db, admin):
    client.get(f"{API}/features", headers=admin)
    client.get(f"{API}/roles?x=1", headers=admin)
    client.get(f"{API}/roles/nope", headers=admin)
    entry = db.audit_log.find_one({"action": "admin.call", "target_id": f"GET {API}/roles"})
    assert entry["actor"] == "user:admin" and entry["target_type"] == "endpoint" and entry["after"] == {"args": {"x": "1"}}
    assert calls(db, f"GET {API}/features") == 1 and calls(db, f"GET {API}/roles/nope") == 1


def test_existing_admin_endpoints_use_the_same_gate(client, db, admin, user, headers):
    assert client.get("/api/v1/admin/errors", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/errors", headers=admin).status_code == 200
    assert calls(db, "GET /api/v1/admin/errors") == 1


# --- reads ----------------------------------------------------------------------------------------------------------

def test_features_and_roles(client, db, admin):
    features = body(client.get(f"{API}/features", headers=admin))
    assert {"key": "values.max", "type": "limit", "default": 10} in features
    roles = body(client.get(f"{API}/roles", headers=admin))
    assert [r["_id"] for r in roles["items"]] == ["admin", "advanced", "free", "moderator", "premium"]
    assert roles["default_role"] == "free"
    assert next(r for r in roles["items"] if r["_id"] == "admin")["active_assignments"] == 1
    free = body(client.get(f"{API}/roles/free", headers=admin))
    assert free["built_in"] is True and free["features"]["values.max"] == {"limit": 10}
    assert client.get(f"{API}/roles/nope", headers=admin).status_code == 404


# --- writes ---------------------------------------------------------------------------------------------------------

def test_create_validates_against_the_registry(client, db, admin):
    bad = client.post(f"{API}/roles", headers=admin, json={"_id": "beta", "name": "Beta",
                                                             "features": {"social.chatt": {"enabled": True}}})
    assert bad.status_code == 400 and "social.chatt" in bad.get_json()["message"]
    wrong_type = client.post(f"{API}/roles", headers=admin, json={"_id": "beta", "name": "Beta",
                                                                    "features": {"values.max": {"enabled": True}}})
    assert wrong_type.status_code == 400
    assert client.post(f"{API}/roles", headers=admin, json={"name": "No id"}).status_code == 400
    assert client.post(f"{API}/roles", headers=admin, json={"_id": "x", "name": "Bad id"}).status_code == 400
    assert client.post(f"{API}/roles", headers=admin,
                       json={"_id": "beta", "name": "B", "built_in": True}).status_code == 400   # not editable
    assert db.roles.count_documents({"_id": "beta"}) == 0


def test_create_bumps_the_version_and_audits(client, db, admin):
    version = settings(db)["version"]
    res = client.post(f"{API}/roles", headers=admin, json={"_id": "beta", "name": "Beta testers",
                                                             "features": {"social.chat": {"enabled": True}}})
    assert res.status_code == 201
    doc = db.roles.find_one({"_id": "beta"})
    assert doc["built_in"] is False and doc["version"] == 1 and doc["updated_by"] == "user:admin"
    assert settings(db)["version"] == version + 1
    entry = db.audit_log.find_one({"action": "role.create"})
    assert entry["target_id"] == "beta" and entry["before"] is None
    assert entry["after"]["features"] == {"social.chat": {"enabled": True}}
    assert client.post(f"{API}/roles", headers=admin, json={"_id": "beta", "name": "Again"}).status_code == 409


def test_staff_roles_can_never_be_billable(client, db, admin):
    res = client.put(f"{API}/roles/moderator", headers=admin,
                     json={"name": "Moderator", "assignable_by_billing": True, "features": {}})
    assert res.status_code == 400


def test_replace_changes_behaviour_for_users_on_the_next_request(client, db, admin):
    insert_user(db, user_id="u9", email="u9@example.com")
    assert entitlements("u9", db=db).limit("values.max") == 10
    free = db.roles.find_one({"_id": "free"})
    res = client.put(f"{API}/roles/free", headers=admin,
                     json={"name": "Free", "description": "x", "features": {**free["features"], "values.max": {"limit": 12}}})
    assert res.status_code == 200
    doc = db.roles.find_one({"_id": "free"})
    assert doc["built_in"] is True and doc["version"] == free["version"] + 1 and doc["updated_by"] == "user:admin"
    assert entitlements("u9", db=db).limit("values.max") == 12          # global version bumped: no stale cache
    entry = db.audit_log.find_one({"action": "role.update", "target_id": "free"})
    assert entry["before"]["features"]["values.max"] == {"limit": 10}
    assert entry["after"]["features"]["values.max"] == {"limit": 12}
    assert client.put(f"{API}/roles/free", headers=admin, json={"_id": "other", "name": "F"}).status_code == 400
    assert client.put(f"{API}/roles/nope", headers=admin, json={"name": "F"}).status_code == 404


def test_patch_features_sets_and_removes_keys(client, db, admin):
    res = client.patch(f"{API}/roles/free/features", headers=admin,
                       json={"social.chat": {"enabled": True}, "values.max": None})
    assert res.status_code == 200
    features = db.roles.find_one({"_id": "free"})["features"]
    assert features["social.chat"] == {"enabled": True} and "values.max" not in features
    assert features["reports.enabled"] == {"enabled": True}                  # untouched keys stay
    unknown = client.patch(f"{API}/roles/free/features", headers=admin, json={"nope.key": None})
    assert unknown.status_code == 400 and unknown.get_json()["fields"] == [{"field": "nope.key", "rule": "unknown_feature"}]
    bad = client.patch(f"{API}/roles/free/features", headers=admin, json={"social.chat": {"limit": 3}})
    assert bad.status_code == 400
    assert db.audit_log.count_documents({"action": "role.update", "target_id": "free"}) == 1


def test_delete_rules(client, db, admin):
    assert client.delete(f"{API}/roles/premium", headers=admin).get_json()["code"] == "ROLE_BUILT_IN"
    client.post(f"{API}/roles", headers=admin, json={"_id": "beta", "name": "Beta"})
    insert_user(db, user_id="u9", email="u9@example.com")
    grant(db, "u9", "beta", granted_by="t")
    res = client.delete(f"{API}/roles/beta", headers=admin)
    assert res.status_code == 409 and res.get_json()["code"] == "ROLE_IN_USE"
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": "beta"}})
    assert client.delete(f"{API}/roles/beta", headers=admin).get_json()["code"] == "ROLE_IS_DEFAULT"
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": "free"}})
    db.role_assignments.update_many({"role": "beta"}, {"$unset": {"active": ""}})
    version = settings(db)["version"]
    assert client.delete(f"{API}/roles/beta", headers=admin).status_code == 204
    assert db.roles.find_one({"_id": "beta"}) is None and settings(db)["version"] == version + 1
    assert db.audit_log.find_one({"action": "role.delete"})["before"]["name"] == "Beta"
    assert client.delete(f"{API}/roles/beta", headers=admin).status_code == 404


def test_routes_are_registered():
    rules = {r.rule for r in APP.url_map.iter_rules()}
    assert {f"{API}/features", f"{API}/roles", f"{API}/roles/<role_id>", f"{API}/roles/<role_id>/features"} <= rules
