"""GET /me/entitlements (I-07.12)."""
import datetime

import pytest

from conftest import auth
from rbac import service
from rbac.assignments import grant, revoke


@pytest.fixture(autouse=True)
def fresh_cache():
    service.CACHE.clear()
    yield
    service.CACHE.clear()


def test_requires_a_token(client):
    assert client.get("/me/entitlements").status_code == 401


def test_free_user_gets_the_default_plan(client, user, headers):
    res = client.get("/me/entitlements", headers=headers)
    assert res.status_code == 200
    assert res.headers["Cache-Control"] == "no-store"
    data = res.get_json()
    assert (data["plan"], data["plan_name"], data["roles"]) == ("free", "Free", ["free"])
    assert data["features"]["values.max"] == 10
    assert data["features"]["social.chat"] is True and data["features"]["reports.compare"] is False
    assert data["features"]["actions.google_calendar"] is True
    assert client.get("/api/v1/me/entitlements", headers=headers).get_json() == data


def test_paid_and_staff_roles(client, db, user):
    grant(db, user["_id"], "admin", granted_by="t", now=datetime.datetime(2025, 1, 1))
    grant(db, user["_id"], "premium", granted_by="t", now=datetime.datetime(2025, 6, 1))
    data = client.get("/me/entitlements", headers=auth(user["_id"])).get_json()
    assert data["plan"] == "premium" and data["plan_name"] == "Premium"          # staff roles are never the plan
    assert set(data["roles"]) == {"admin", "premium", "free"}
    assert data["features"]["values.max"] is None and data["features"]["admin.access"] is True


def test_reflects_a_revoke_on_the_next_request(client, db, user):
    grant(db, user["_id"], "advanced", granted_by="t")
    assert client.get("/me/entitlements", headers=auth(user["_id"])).get_json()["plan"] == "advanced"
    revoke(db, user["_id"], "advanced", revoked_by="t")
    assert client.get("/me/entitlements", headers=auth(user["_id"])).get_json()["plan"] == "free"
