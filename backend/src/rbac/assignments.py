"""Granting and revoking roles (I-07.11, plans/07 §7.4/§7.6/§7.7). The only code that writes `role_assignments`.

* A live assignment has `active: true`; the unique index `uniq_active_user_role` allows one per (user, role).
* `grant` is idempotent: an existing live grant is kept (its expiry updated if a different one is asked for); a
  grant that has expired but still carries the flag is lapsed first.
* `revoke` sets `revoked_at`/`revoked_by` and drops the flag, so history stays. The last active admin can't be
  revoked unless `force=True` (break-glass, audited as `role.revoke.break_glass`).
* Billing may only grant roles marked `assignable_by_billing`, never staff roles.
* Every change bumps the user's entitlement version and writes an `audit_log` entry.
"""
from pymongo.errors import DuplicateKeyError

from rbac import audit
from rbac.models import STAFF_ROLES, Assignment
from rbac.service import bump_user_version
from util.time_util import utcnow

ADMIN_ROLE = "admin"


class RbacError(ValueError):
    pass


class UnknownRole(RbacError):
    pass


class NotAllowed(RbacError):
    pass


class LastAdmin(RbacError):
    pass


def _summary(doc):
    if not doc:
        return None
    return {k: doc.get(k) for k in ("role", "source", "granted_by", "expires_at", "revoked_at", "revoked_by", "note")
            if doc.get(k) is not None}


def live(db, user_id, role):
    return db.role_assignments.find_one({"user_id": user_id, "role": role, "active": True})


def _lapse(db, doc, now):
    db.role_assignments.update_one({"_id": doc["_id"], "active": True},
                                   {"$set": {"revoked_at": now, "revoked_by": "system:expired"},
                                    "$unset": {"active": ""}})


def active_admin_count(db, now=None, exclude_user=None):
    now = now or utcnow()
    query = {"role": ADMIN_ROLE, "active": True, "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}]}
    if exclude_user is not None:
        query["user_id"] = {"$ne": exclude_user}
    return db.role_assignments.count_documents(query)


def grant(db, user_id, role, *, granted_by, source="manual", expires_at=None, note="", now=None, ip=None, secret=None):
    """Give `user_id` the role. Returns (assignment doc, "created" | "updated" | "unchanged")."""
    now = now or utcnow()
    role_doc = db.roles.find_one({"_id": role})
    if role_doc is None:
        raise UnknownRole(f"Role {role!r} doesn't exist.")
    if source == "billing" and (role in STAFF_ROLES or not role_doc.get("assignable_by_billing")):
        raise NotAllowed(f"Billing can't grant {role!r}.")
    new = Assignment(user_id=user_id, role=role, source=source, granted_by=granted_by, granted_at=now,
                     expires_at=expires_at, note=note or "")

    current = live(db, user_id, role)
    if current is not None and current.get("revoked_at") is None and (
            current.get("expires_at") is None or current["expires_at"] > now):
        if current.get("expires_at") == expires_at:
            return current, "unchanged"
        db.role_assignments.update_one({"_id": current["_id"]}, {"$set": {"expires_at": expires_at}})
        after = {**current, "expires_at": expires_at}
        bump_user_version(db, user_id)
        audit.record(db, granted_by, "role.update", "user", user_id, _summary(current), _summary(after), ip, secret, now)
        return after, "updated"
    if current is not None:
        _lapse(db, current, now)

    doc = {**new.to_bson(), "active": True}
    doc.pop("_id", None)
    try:
        db.role_assignments.insert_one(doc)
    except DuplicateKeyError:                   # a concurrent grant won: same outcome
        return live(db, user_id, role), "unchanged"
    bump_user_version(db, user_id)
    audit.record(db, granted_by, "role.grant", "user", user_id, None, _summary(doc), ip, secret, now)
    return doc, "created"


def revoke(db, user_id, role, *, revoked_by, note="", force=False, now=None, ip=None, secret=None):
    """Take the role away. Returns "revoked" or "not_assigned". LastAdmin unless `force` for the last admin."""
    now = now or utcnow()
    current = live(db, user_id, role)
    if current is None:
        return "not_assigned"
    last_admin = role == ADMIN_ROLE and active_admin_count(db, now, exclude_user=user_id) == 0
    if last_admin and not force:
        raise LastAdmin("Can't revoke the last active admin.")
    changes = {"revoked_at": now, "revoked_by": revoked_by}
    result = db.role_assignments.update_one({"_id": current["_id"], "active": True},
                                            {"$set": changes, "$unset": {"active": ""}})
    if result.modified_count == 0:
        return "not_assigned"
    bump_user_version(db, user_id)
    after = {**_summary({**current, **changes}), **({"note": note} if note else {})}
    action = "role.revoke.break_glass" if last_admin else "role.revoke"
    audit.record(db, revoked_by, action, "user", user_id, _summary(current), after, ip, secret, now)
    return "revoked"
