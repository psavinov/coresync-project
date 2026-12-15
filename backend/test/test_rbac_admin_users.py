"""Admin API: user roles, entitlements, audit, settings (I-07.10)."""
import datetime as dt

import pytest

from conftest import APP, auth, insert_user, make_admin
from helpers import body
from rbac.assignments import grant
from rbac.service import entitlements, settings

API = "/api/v1/admin"


@pytest.fixture
def admin(db):
    return make_admin(db)


@pytest.fixture
def target(db):
    return insert_user(db, user_id="t1", email="t1@example.com", email_verified=True)


def future(days=30):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).isoformat()


# --- authorisation matrix ---------------------------------------------------------------------------------------------

ENDPOINTS = [
    ("GET", f"{API}/features", None), ("GET", f"{API}/roles", None), ("GET", f"{API}/roles/free", None),
    ("POST", f"{API}/roles", {"_id": "beta", "name": "Beta"}), ("PUT", f"{API}/roles/free", {"name": "Free"}),
    ("PATCH", f"{API}/roles/free/features", {}), ("DELETE", f"{API}/roles/nope", None),
    ("GET", f"{API}/users/t1/roles", None), ("GET", f"{API}/users/t1/entitlements", None),
    ("POST", f"{API}/users/t1/roles", {"role": "advanced", "note": "comp"}),
    ("DELETE", f"{API}/users/t1/roles/advanced", None), ("DELETE", f"{API}/users/t1/sessions", None),
    ("GET", f"{API}/accounts", None), ("POST", f"{API}/users/t1/verification-email", {}),   # BI-014
    ("DELETE", f"{API}/users/t1/mfa", None),
    ("GET", f"{API}/audit", None), ("GET", f"{API}/settings", None), ("PUT", f"{API}/settings", {"default_role": "free"}),
    ("GET", f"{API}/errors", None), ("GET", f"{API}/csp-reports", None),
    ("GET", f"{API}/flags", None), ("GET", f"{API}/flags/nope", None), ("POST", f"{API}/flags", {"_id": "f1"}),
    ("PUT", f"{API}/flags/nope", {}), ("PATCH", f"{API}/flags/nope", {}), ("DELETE", f"{API}/flags/nope", None),
    ("GET", f"{API}/flags/nope/evaluate", None), ("PUT", f"{API}/users/t1/cohorts", {"cohorts": []}),
    ("GET", f"{API}/jobs/queues", None), ("GET", f"{API}/jobs/failed", None),
    ("POST", f"{API}/jobs/failed/f0/retry", None), ("POST", f"{API}/jobs/failed/f0/discard", None),
    ("GET", f"{API}/experiments", None), ("POST", f"{API}/experiments", {}), ("GET", f"{API}/experiments/x0", None),
    ("PATCH", f"{API}/experiments/x0", {}), ("DELETE", f"{API}/experiments/x0", None),
    ("POST", f"{API}/experiments/x0/start", None), ("POST", f"{API}/experiments/x0/stop", None),
    ("GET", f"{API}/experiments/x0/results", None),
    ("GET", f"{API}/tickets", None), ("GET", f"{API}/tickets/k0", None), ("PATCH", f"{API}/tickets/k0", {}),
    ("POST", f"{API}/tickets/k0/replies", {"body": "x"}), ("GET", f"{API}/tickets/k0/attachments/a0", None),
    ("GET", f"{API}/suggestions/values", None), ("POST", f"{API}/suggestions/values", {}),
    ("GET", f"{API}/suggestions/values/s0", None), ("PUT", f"{API}/suggestions/values/s0", {}),
    ("DELETE", f"{API}/suggestions/values/s0", None), ("POST", f"{API}/suggestions/import", {"dry_run": True}),
    ("GET", f"{API}/metrics", None), ("GET", f"{API}/metrics.csv", None),
]
# Moderator tools (I-06.19): `moderation.access`, so moderators get in as well as admins.
MODERATION_ENDPOINTS = [
    ("GET", f"{API}/social/reports", None), ("GET", f"{API}/social/reports/r0", None),
    ("PATCH", f"{API}/social/reports/r0", {"status": "dismissed"}),
    ("POST", f"{API}/users/t1/suspend", {"action": "warn", "reason": "x"}),
]


@pytest.mark.parametrize("method, url, payload", MODERATION_ENDPOINTS)
def test_moderation_matrix(client, db, target, method, url, payload):
    insert_user(db, user_id="plain", email="plain@example.com", email_verified=True, mfa={"enabled": True})
    insert_user(db, user_id="mod", email="mod@example.com", email_verified=True, mfa={"enabled": True})
    grant(db, "mod", "moderator", granted_by="t")
    admin = make_admin(db)

    def call(headers):
        return client.open(url, method=method, headers=headers, json=payload).status_code

    assert call({}) == 401
    assert call(auth("plain", mfa=True)) == 403
    assert call(auth("mod", mfa=True)) not in (401, 403)
    assert call(admin) not in (401, 403)


@pytest.mark.parametrize("method, url, payload", ENDPOINTS)
def test_authorisation_matrix(client, db, target, method, url, payload):
    insert_user(db, user_id="plain", email="plain@example.com", email_verified=True)
    insert_user(db, user_id="mod", email="mod@example.com", email_verified=True)
    grant(db, "mod", "moderator", granted_by="t")
    admin = make_admin(db)

    def call(headers):
        return client.open(url, method=method, headers=headers, json=payload).status_code

    assert call({}) == 401                                            # anonymous
    assert call(auth("plain")) == 403                                 # user
    assert call(auth("mod")) == 403                                   # moderator
    assert call(admin) not in (401, 403)                              # admin
    assert db.audit_log.count_documents({"action": "admin.call", "actor": "user:admin"}) == 1


def test_all_admin_routes_are_in_the_matrix():
    routes = {(m, r.rule) for r in APP.url_map.iter_rules() if r.rule.startswith(API) for m in r.methods
              if m not in ("HEAD", "OPTIONS")}
    covered = {(m, u.replace("/suggestions/values/s0", "/suggestions/<kind>/<template_id>").replace("/suggestions/values", "/suggestions/<kind>").replace("/attachments/a0", "/attachments/<attachment_id>").replace("/tickets/k0", "/tickets/<ticket_id>").replace("/reports/r0", "/reports/<report_id>").replace("/experiments/x0", "/experiments/<key>").replace("/failed/f0/", "/failed/<failed_id>/").replace("/flags/nope", "/flags/<key>").replace("/free", "/<role_id>").replace("/nope", "/<role_id>").replace("/t1/", "/<user_id>/")
                .replace("/roles/advanced", "/roles/<role>")) for m, u, _ in ENDPOINTS + MODERATION_ENDPOINTS}
    assert {r for r in routes if "<fingerprint>" not in r[1]} <= covered


# --- user roles ------------------------------------------------------------------------------------------------------

def test_grant_inspect_and_revoke(client, db, admin, target):
    res = client.post(f"{API}/users/t1/roles", headers=admin,
                      json={"role": "premium", "note": "beta tester", "expires_at": future()})
    assert res.status_code == 201 and body(res)["outcome"] == "created"
    assert client.post(f"{API}/users/t1/roles", headers=admin,
                       json={"role": "premium", "note": "again", "expires_at": body(res)["assignment"]["expires_at"]}
                       ).status_code in (200, 201)
    entry = db.audit_log.find_one({"action": "role.grant", "target_id": "t1"})
    assert entry["actor"] == "user:admin" and entry["after"]["note"] == "beta tester" and entry["ip_hash"]

    roles = body(client.get(f"{API}/users/t1/roles", headers=admin))
    assert [a["role"] for a in roles["active"]] == ["premium"] and roles["default_role"] == "free"
    ents = body(client.get(f"{API}/users/t1/entitlements", headers=admin))
    assert ents["plan"] == "premium" and ents["features"]["values.max"] is None and ents["valid_until"]
    assert entitlements("t1", db=db).limit("values.max") is None                # applies on the next request

    assert client.delete(f"{API}/users/t1/roles/premium?note=ended", headers=admin).status_code == 204
    roles = body(client.get(f"{API}/users/t1/roles", headers=admin))
    assert roles["active"] == [] and roles["history"][0]["revoked_by"] == "user:admin"
    assert db.audit_log.find_one({"action": "role.revoke"})["after"]["note"] == "ended"
    assert client.delete(f"{API}/users/t1/roles/premium", headers=admin).status_code == 404


def test_plan_change_notifies_the_user_once_per_change(client, db, admin, target):
    """B-078: grant and revoke of a tier each leave one "Your plan changed to <plan>"; no-ops and staff roles don't."""
    changes = lambda: [n["i18n"]["params"] for n in db.notifications.find(                    # noqa: E731
        {"user_id": "t1", "i18n.code": "ROLE_CHANGED"}).sort("created_at", 1)]
    assert client.post(f"{API}/users/t1/roles", headers=admin, json={"role": "advanced", "note": "comp"}).status_code == 201
    assert changes() == [{"old": "Free", "new": "Advanced"}]
    assert client.post(f"{API}/users/t1/roles", headers=admin, json={"role": "advanced", "note": "again"}).status_code == 200
    assert client.post(f"{API}/users/t1/roles", headers=admin, json={"role": "moderator", "note": "mod"}).status_code == 201
    assert len(changes()) == 1                                                  # same plan: nothing new
    assert client.delete(f"{API}/users/t1/roles/advanced?note=ended", headers=admin).status_code == 204
    assert changes() == [{"old": "Free", "new": "Advanced"}, {"old": "Advanced", "new": "Free"}]
    assert client.delete(f"{API}/users/t1/roles/moderator", headers=admin).status_code == 204
    assert len(changes()) == 2


def test_grant_validation(client, db, admin, target):
    post = lambda payload, uid="t1": client.post(f"{API}/users/{uid}/roles", headers=admin, json=payload)  # noqa: E731
    assert post({"role": "premium"}).status_code == 400                                    # note required
    assert post({"role": "ghost", "note": "x"}).get_json()["code"] == "UNKNOWN_ROLE"
    assert post({"role": "premium", "note": "x", "expires_at": "soon"}).get_json()["code"] == "INVALID_DATE"
    assert post({"role": "premium", "note": "x", "expires_at": "2020-01-01T00:00:00Z"}).status_code == 400
    assert post({"role": "premium", "note": "x", "source": "billing"}).status_code == 400   # always manual
    assert post({"role": "premium", "note": "x"}, uid="nobody").status_code == 404
    insert_user(db, user_id="unverified", email="u@example.com")
    assert post({"role": "moderator", "note": "x"}, uid="unverified").get_json()["code"] == "EMAIL_NOT_VERIFIED"
    assert post({"role": "advanced", "note": "x"}, uid="unverified").status_code == 201    # tiers are fine


def test_an_admin_cant_remove_their_own_admin_role(client, db, admin, target):
    res = client.delete(f"{API}/users/admin/roles/admin", headers=admin)
    assert res.status_code == 409 and res.get_json()["code"] == "OWN_ADMIN_ROLE"
    assert client.post(f"{API}/users/t1/roles", headers=admin, json={"role": "admin", "note": "co-founder"}).status_code == 201
    db.users.update_one({"_id": "t1"}, {"$set": {"mfa": {"enabled": True}}})
    t1 = auth("t1", mfa=True)
    assert client.delete(f"{API}/users/admin/roles/admin", headers=t1).status_code == 204   # another admin may
    assert client.delete(f"{API}/users/t1/roles/admin", headers=t1).get_json()["code"] == "OWN_ADMIN_ROLE"


def test_last_admin_rule_is_409(client, db, admin, target, monkeypatch):
    from rbac import assignments
    monkeypatch.setattr(assignments, "active_admin_count", lambda *a, **k: 0)
    grant(db, "t1", "admin", granted_by="t")
    res = client.delete(f"{API}/users/t1/roles/admin", headers=admin)
    assert res.status_code == 409 and res.get_json()["code"] == "LAST_ADMIN"


# --- audit -------------------------------------------------------------------------------------------------------------

def test_audit_search(client, db, admin, target):
    client.post(f"{API}/users/t1/roles", headers=admin, json={"role": "advanced", "note": "comp"})
    client.get(f"{API}/roles", headers=admin)
    data = body(client.get(f"{API}/audit?target=t1", headers=admin))
    assert [e["action"] for e in data["items"]] == ["role.grant"]
    calls = body(client.get(f"{API}/audit?actor=user:admin&action=admin.call&limit=2", headers=admin))
    assert len(calls["items"]) == 2 and calls["next_before"]
    older = body(client.get(f"{API}/audit?action=admin.call&before={calls['next_before']}", headers=admin))
    assert all(e["at"] < calls["next_before"] for e in older["items"])
    assert body(client.get(f"{API}/audit?from=2999-01-01T00:00:00Z", headers=admin))["items"] == []
    assert client.get(f"{API}/audit?to=nope", headers=admin).get_json()["code"] == "INVALID_DATE"


# --- settings ----------------------------------------------------------------------------------------------------------

def test_settings(client, db, admin, target):
    assert body(client.get(f"{API}/settings", headers=admin))["default_role"] == "free"
    for role in ("admin", "moderator"):
        assert client.put(f"{API}/settings", headers=admin, json={"default_role": role}).status_code == 409
    client.post(f"{API}/roles", headers=admin, json={"_id": "sneaky", "name": "S",
                                                     "features": {"admin.access": {"enabled": True}}})
    assert client.put(f"{API}/settings", headers=admin, json={"default_role": "sneaky"}).status_code == 409
    assert client.put(f"{API}/settings", headers=admin, json={"default_role": "ghost"}).status_code == 400
    version = settings(db)["version"]
    res = client.put(f"{API}/settings", headers=admin, json={"default_role": "advanced"})
    assert res.status_code == 200 and body(res)["default_role"] == "advanced" and settings(db)["version"] == version + 1
    assert entitlements("t1", db=db).enabled("reports.compare") is True
    entry = db.audit_log.find_one({"action": "settings.update"})
    assert entry["before"] == {"default_role": "free"} and entry["after"] == {"default_role": "advanced"}


# --- SF-005: staff end a user's sessions -----------------------------------------------------------------------------

def test_staff_end_every_session_of_a_user(client, db, admin, target):
    import datetime as _dt
    future_ = _dt.datetime(2100, 1, 1)
    db.sessions.insert_many([{"_id": f"s{i}", "user_id": "t1", "expires_at": future_} for i in range(2)]
                            + [{"_id": "keep", "user_id": "other", "expires_at": future_}])
    db.users.update_one({"_id": "t1"}, {"$set": {"pending_email": "intruder@example.com"}})
    stolen = auth("t1")
    assert client.patch("/users/t1", headers=stolen, json={"name": "T"}).status_code == 200

    resp = client.delete(f"{API}/users/t1/sessions?note=takeover%20ticket%2042", headers=admin)
    assert resp.status_code == 200 and body(resp) == {"ended": 2}

    assert db.sessions.count_documents({"user_id": "t1"}) == 0 and db.sessions.find_one({"_id": "keep"})
    stored = db.users.find_one({"_id": "t1"})
    assert stored["token_version"] == 1 and "pending_email" not in stored
    assert client.patch("/users/t1", headers=stolen, json={"name": "T"}).status_code == 401          # old access tokens are dead
    entry = db.audit_log.find_one({"action": "user.sessions_end"})
    assert entry["actor"] == "user:admin" and entry["target_id"] == "t1"
    assert entry["after"] == {"sessions": 2, "note": "takeover ticket 42"}


def test_end_sessions_unknown_user_and_own_account(client, db, admin, target):
    assert client.delete(f"{API}/users/nobody/sessions", headers=admin).status_code == 404
    own = client.delete(f"{API}/users/admin/sessions", headers=admin)
    assert own.status_code == 409 and body(own)["code"] == "OWN_SESSIONS"
