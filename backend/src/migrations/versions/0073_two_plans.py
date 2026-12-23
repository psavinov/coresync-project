"""Two plans (I-07.15, 2026-12-23): Advanced is retired and everyone on it gets Premium, which has every feature of it.

* live `role_assignments` move to `premium` with their source, expiry and note (an existing Premium one wins);
* stored subscriptions count as Premium (same price at Stripe), the catalogue entry is no longer on sale;
* flags targeted at `advanced` target `premium`; the default role follows, if an admin had set it;
* the role document goes. If an admin edited it so that it gives something Premium doesn't, it stays with its holders
  and is only taken off sale: nobody loses a feature.

Idempotent."""
import logging

from flags.service import bump_version
from rbac.features import FEATURES, spec
from rbac.seed import seed
from rbac.service import bump_global_version
from rbac.upgrades import _improves
from util.time_util import utcnow

log = logging.getLogger(__name__)
OLD, NEW = "advanced", "premium"


def _extras(old, new):
    """Features the old role gives beyond the new one."""
    out = []
    for key, grant in (old.get("features") or {}).items():
        if key not in FEATURES:
            continue
        mine = (new.get("features") or {}).get(key) or {}
        current = mine.get("enabled") is True if spec(key)["type"] == "bool" else mine.get("limit", 0)
        if _improves(spec(key)["type"], grant, current):
            out.append(key)
    return out


def up(db):
    seed(db)
    old = db.roles.find_one({"_id": OLD})
    extras = _extras(old, db.roles.find_one({"_id": NEW})) if old else []
    if extras:
        log.warning("role %s gives more than %s (%s): kept for its holders", OLD, NEW, ", ".join(sorted(extras)))
        db.roles.update_one({"_id": OLD}, {"$set": {"assignable_by_billing": False, "built_in": False}})
    else:
        for doc in list(db.role_assignments.find({"role": OLD, "active": True})):
            if db.role_assignments.count_documents({"user_id": doc["user_id"], "role": NEW, "active": True}, limit=1):
                _merge(db, doc)
            else:
                db.role_assignments.update_one({"_id": doc["_id"]}, {"$set": {"role": NEW}})
        db.rbac_settings.update_many({"default_role": OLD}, {"$set": {"default_role": NEW}})
        db.roles.delete_one({"_id": OLD})
        for flag in list(db.flags.find({"targeting.roles": OLD}, {"targeting": 1})):
            roles = list(dict.fromkeys(NEW if r == OLD else r for r in flag["targeting"]["roles"]))
            db.flags.update_one({"_id": flag["_id"]}, {"$set": {"targeting.roles": roles}})
        bump_version(db)
    db.subscriptions.update_many({"plan": OLD}, {"$set": {"plan": NEW}})
    db.plans_catalog.update_one({"_id": OLD}, {"$set": {"active": False}})
    bump_global_version(db)


def _merge(db, doc):
    """The user has Premium too: keep whichever lasts longer, then end the Advanced one."""
    mine = db.role_assignments.find_one({"user_id": doc["user_id"], "role": NEW, "active": True})
    if mine.get("expires_at") and (doc.get("expires_at") is None or doc["expires_at"] > mine["expires_at"]):
        db.role_assignments.update_one({"_id": mine["_id"]}, {"$set": {
            "expires_at": doc.get("expires_at"), "source": doc.get("source"), "note": doc.get("note")}})
    db.role_assignments.update_one({"_id": doc["_id"]}, {
        "$set": {"revoked_at": utcnow(), "revoked_by": "migration:0073"}, "$unset": {"active": ""}})


def down(db):
    """Who had Advanced isn't recorded; Premium has all of it, so there is nothing to undo for the users."""
