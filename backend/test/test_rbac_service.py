"""Entitlement service (I-07.05): merge rules, expiry, revocation, default-role fallback, cache invalidation."""
import datetime

import pytest
from flask import g

from rbac import service
from rbac.service import bump_global_version, bump_user_version, compute, entitlements, merge
from util.time_util import utcnow


@pytest.fixture(autouse=True)
def fresh_cache():
    service.CACHE.clear()
    yield
    service.CACHE.clear()


def assign(db, user_id, role, **extra):
    doc = {"user_id": user_id, "role": role, "source": "manual", "granted_at": utcnow(), "active": True, **extra}
    db.role_assignments.insert_one(doc)
    return doc


def test_merge_semantics():
    a = {"features": {"social.chat": {"enabled": False}, "values.max": {"limit": 10},
                      "social.max_contacts": {"limit": 3}}}
    b = {"features": {"social.chat": {"enabled": True}, "values.max": {"limit": 25},
                      "social.max_contacts": {"limit": None}}}
    merged = merge([a, b])
    assert merged["social.chat"] is True                      # OR
    assert merged["values.max"] == 25                         # max
    assert merged["social.max_contacts"] is None              # unlimited wins
    assert merged["admin.access"] is False                    # undefined → registry default
    assert merge([a])["social.chat"] is False
    assert merge([])["values.max"] == 10 and merge([])["goals.max_per_value"] is None


def test_default_role_when_nothing_is_assigned(db, user):
    ent = entitlements(user["_id"], db=db)
    assert ent.roles == ("free",) and ent.assigned == ()
    assert ent.limit("values.max") == 10 and ent.enabled("reports.compare") is False and ent.enabled("social.chat") is True


def test_assigned_roles_merge_with_the_default(db, user):
    assign(db, user["_id"], "admin")                          # staff role alone still gets the free tier
    ent = compute(db, user["_id"])[0]
    assert ent.roles == ("admin", "free") and ent.assigned == ("admin",)
    assert ent.enabled("admin.access") and ent.limit("values.max") == 10
    assign(db, user["_id"], "premium")
    ent = compute(db, user["_id"])[0]
    assert ent.limit("values.max") is None and ent.enabled("suggestions.ai")


def test_expired_and_revoked_assignments_are_ignored(db, user):
    now = utcnow()
    assign(db, user["_id"], "premium", expires_at=now - datetime.timedelta(seconds=1))
    assign(db, user["_id"], "moderator", revoked_at=now)        # revoked but flag left: still ignored
    assign(db, user["_id"], "admin", active=None)              # flag removed on revoke
    assert compute(db, user["_id"])[0].roles == ("free",)


def test_unknown_roles_are_ignored_and_default_role_follows_settings(db, user):
    assign(db, user["_id"], "ghost")
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": "premium"}})
    ent = compute(db, user["_id"])[0]
    assert ent.roles == ("premium",) and ent.limit("values.max") is None


def test_type_mismatch_is_an_error(db, user):
    ent = compute(db, user["_id"])[0]
    with pytest.raises(TypeError):
        ent.enabled("values.max")
    with pytest.raises(TypeError):
        ent.limit("social.chat")
    with pytest.raises(ValueError):
        ent.enabled("no.such")


def test_cached_until_user_version_bump(db, user):
    assert entitlements(user["_id"], db=db).limit("values.max") == 10
    assign(db, user["_id"], "premium")
    assert entitlements(user["_id"], db=db).limit("values.max") == 10      # cached (≤ 60 s)
    bump_user_version(db, user["_id"])
    assert entitlements(user["_id"], db=db).limit("values.max") is None      # next call after the bump


def test_role_edit_applies_after_global_version_bump(db, user):
    assert entitlements(user["_id"], db=db).limit("values.max") == 10
    free = db.roles.find_one({"_id": "free"})["features"]
    db.roles.update_one({"_id": "free"}, {"$set": {"features": {**free, "values.max": {"limit": 15}}}})
    assert entitlements(user["_id"], db=db).limit("values.max") == 10
    bump_global_version(db)
    assert entitlements(user["_id"], db=db).limit("values.max") == 15


def test_cache_ends_when_an_assignment_expires(db, user, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(service.CACHE, "clock", lambda: clock[0])
    now = utcnow()
    assign(db, user["_id"], "premium", expires_at=now + datetime.timedelta(seconds=5))
    assert entitlements(user["_id"], db=db, now=now).limit("values.max") is None
    clock[0] += 6
    later = now + datetime.timedelta(seconds=6)
    assert entitlements(user["_id"], db=db, now=later).roles == ("free",)


def test_cache_ttl(db, user, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(service.CACHE, "clock", lambda: clock[0])
    entitlements(user["_id"], db=db)
    assign(db, user["_id"], "premium")
    clock[0] += 59
    assert entitlements(user["_id"], db=db).limit("values.max") == 10
    clock[0] += 2
    assert entitlements(user["_id"], db=db).limit("values.max") is None


def test_per_request_memo(app, db, user):
    with app.test_request_context():
        g.current_user = db.users.find_one({"_id": user["_id"]})
        first = entitlements(user["_id"], db=db)
        assign(db, user["_id"], "premium")
        bump_user_version(db, user["_id"])
        assert entitlements(user["_id"], db=db) is first                  # same request: same answer
        service.forget(user["_id"])
        g.current_user = db.users.find_one({"_id": user["_id"]})
        assert entitlements(user["_id"], db=db).limit("values.max") is None


def test_as_dict(db, user):
    data = compute(db, user["_id"])[0].as_dict()
    assert data["roles"] == ["free"] and data["features"]["values.max"] == 10
