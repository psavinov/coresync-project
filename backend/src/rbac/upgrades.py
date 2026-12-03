"""Upgrade hints (I-07.13, plans/07 §7.5): "Available on Advanced" instead of a dead end.

For a feature the user lacks (or a limit they've hit), the hint is the **lowest-ranked** billing-assignable role
(`assignable_by_billing`, ordered by `rank`) that would improve it: enables a bool feature, or allows more than the
user's current limit (`None` = unlimited counts as more). Staff roles are never offered. `None` when nothing would.
"""
from rbac.features import spec


def plans(db):
    """Billing-assignable roles, smallest first."""
    return sorted(db.roles.find({"assignable_by_billing": True}, {"name": 1, "rank": 1, "features": 1}),
                  key=lambda doc: (doc.get("rank") or 0, doc["_id"]))


def _improves(kind, grant, current):
    if not isinstance(grant, dict):
        return False
    if kind == "bool":
        return grant.get("enabled") is True and current is not True
    if current is None:                          # already unlimited
        return False
    limit = grant.get("limit", 0)
    return limit is None or limit > current


def upgrade_for(ent, feature, plan_docs):
    """{"plan", "plan_name", "limit"?} for `feature` given entitlements `ent`, or None."""
    kind = spec(feature)["type"]
    current = ent.features[feature]
    for doc in plan_docs:
        if doc["_id"] in ent.roles:
            continue
        grant = (doc.get("features") or {}).get(feature)
        if _improves(kind, grant, current):
            hint = {"plan": doc["_id"], "plan_name": doc.get("name") or doc["_id"]}
            if kind == "limit":
                hint["limit"] = grant.get("limit")
            return hint
    return None


def all_upgrades(db, ent):
    """{feature: hint} for every feature an available plan would improve."""
    docs = plans(db)
    out = {}
    for feature in ent.features:
        hint = upgrade_for(ent, feature, docs)
        if hint:
            out[feature] = hint
    return out


def hint(user_id, feature):
    """The hint for one feature of `user_id` (request helpers; never raises)."""
    try:
        from db.connection import get_db
        from rbac.service import entitlements
        db = get_db()
        return upgrade_for(entitlements(user_id, db=db), feature, plans(db))
    except Exception:                                  # a hint must never turn a 403 into a 500
        return None
