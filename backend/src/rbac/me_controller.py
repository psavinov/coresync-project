"""`GET /me/entitlements` (I-07.12, plans/07 §7.5 Frontend): what the signed-in user's plan includes.

    {"features": {"<key>": bool | int | null, …}, "roles": ["premium", "free"],
     "plan": "premium", "plan_name": "Premium",
     "upgrades": {"<key>": {"plan": "advanced", "plan_name": "Advanced", "limit": 25}, …}}   # I-07.13

The frontend only mirrors this to hide or explain features; the backend still enforces every check.
"""
import json

from flask import Blueprint, g

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.service import entitlements, settings
from rbac.upgrades import all_upgrades

bp = Blueprint("rbac_me", __name__)


def plan_of(db, ent):
    """The user's tier: the most recently granted billing-assignable role, else the default role. Staff roles
    (moderator, admin) are never a plan. Returns (role_id, display name)."""
    default_role = settings(db)["default_role"]
    docs = {doc["_id"]: doc for doc in db.roles.find({"_id": {"$in": list(ent.roles)}}, {"name": 1,
                                                                                       "assignable_by_billing": 1})}
    tiers = [r for r in ent.assigned if docs.get(r, {}).get("assignable_by_billing")]
    plan = tiers[-1] if tiers else default_role
    return plan, docs.get(plan, {}).get("name") or plan


@bp.route("/me/entitlements", methods=["GET"])
@bp.route("/api/v1/me/entitlements", methods=["GET"])
@returns_json
@token_required
def my_entitlements():
    db = get_db()
    ent = entitlements(g.current_user["_id"], db=db)
    plan, plan_name = plan_of(db, ent)
    from auth.mfa import is_enabled as mfa_enabled
    from flags import evaluate_all
    staff = ent.features.get("admin.access") or ent.features.get("moderation.access")
    body = {**ent.as_dict(), "plan": plan, "plan_name": plan_name, "upgrades": all_upgrades(db, ent),
            "staff_mfa_required": bool(staff) and not mfa_enabled(g.current_user),   # I-13.05: prompt to enrol
            "flags": evaluate_all(g.current_user, db=db)}                              # I-14.09: useFlag
    return json.dumps(body), 200, {"Cache-Control": "no-store"}
