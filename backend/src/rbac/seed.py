"""Default roles (I-07.04, plans/07 §7.8): seeded idempotently, never overwriting an admin's edits.

`seed(db)` makes sure the five built-in roles and the global settings exist:

* a missing role is created from ROLE_MATRIX (`updated_by: "seed"`);
* a role still owned by the seed (`updated_by == "seed"`) is brought in line with the matrix, so a matrix change in
  code reaches every environment;
* a role an admin has changed (any other `updated_by`) only gains features it doesn't define yet; its existing
  values, name and description are left alone;
* `rbac_settings` (`default_role: "free"`) is created when missing and its `version` bumped whenever a role changed,
  which invalidates entitlement caches (I-07.05).

Running it twice is a no-op: nothing is written when nothing differs.
"""
from rbac.models import Role, RbacSettings
from util.time_util import utcnow

SEED_ACTOR = "seed"
UNLIMITED = None


def _on(*keys):
    return {key: {"enabled": True} for key in keys}


def _off(*keys):
    return {key: {"enabled": False} for key in keys}


def _tier(values_max, snapshots, age_days, requests, invites, contacts, *, paid, ai, goals_shown=UNLIMITED,
          match_pages=3, ai_requests=3):
    features = {
        **_on("reports.enabled", "suggestions.values", "suggestions.goals", "social.enabled",
              "actions.google_calendar", "suggestions.actions", "social.chat",   # beta (2026-12-15): on every plan
              "reports.simulator"),   # RP-04: on every plan during the beta, until RI-002 decides
        **(_on if paid else _off)("reports.auto_weekly", "reports.compare",
                                  "ai.coaching"),     # I-16.13/14 (2026-12-21): Advanced and Premium
        **(_on if ai else _off)("suggestions.ai", "integrations.webhooks"),
        **_off("moderation.access", "admin.access"),
    }
    features.update({
        "values.max": {"limit": values_max},
        "reports.history.max_snapshots": {"limit": snapshots},
        "reports.history.max_age_days": {"limit": age_days},
        "suggestions.requests_per_day": {"limit": requests},
        "suggestions.goals_shown": {"limit": goals_shown},
        "social.invites_per_week": {"limit": invites},
        "social.max_contacts": {"limit": contacts},
        "social.match_pages_per_day": {"limit": match_pages},
        "ai.requests_per_day": {"limit": ai_requests},          # I-16.04 (plans/16 §16.3)
    })
    return features


# Staff roles carry no product features: staff also hold a tier role and the union applies (§7.8).
ROLE_MATRIX = {
    "free": {
        "name": "Free", "description": "Everyone without a paid plan (the default role).",
        "assignable_by_billing": False, "rank": 0,
        "features": _tier(10, 4, 30, 50, 1, 3, paid=False, ai=False, goals_shown=5),
    },
    "advanced": {
        "name": "Advanced", "description": "Paid tier ($2.99 a month).", "assignable_by_billing": True, "rank": 1,
        "features": _tier(25, 52, 365, 200, 10, 50, paid=True, ai=False, match_pages=5,
                      ai_requests=10),
    },
    "premium": {
        "name": "Premium", "description": "Paid tier ($7.99 a month).", "assignable_by_billing": True, "rank": 2,
        "features": _tier(UNLIMITED, UNLIMITED, UNLIMITED, 1000, 30, UNLIMITED, paid=True, ai=True, match_pages=10,
                      ai_requests=30),
    },
    "moderator": {
        "name": "Moderator", "description": "Staff: moderation tools.", "assignable_by_billing": False,
        "features": _on("moderation.access"),
    },
    "admin": {
        "name": "Admin", "description": "Staff: admin API and moderation.", "assignable_by_billing": False,
        "features": _on("moderation.access", "admin.access"),
    },
}


def seed_roles():
    """ROLE_MATRIX as validated `Role` models (a matrix typo fails here, not in production)."""
    return [Role(_id=role_id, built_in=True, updated_by=SEED_ACTOR, **spec) for role_id, spec in ROLE_MATRIX.items()]


def _plan(current, wanted):
    """The `$set` that takes stored role `current` towards `wanted`, respecting admin edits ({} = nothing to do)."""
    if current.get("updated_by") == SEED_ACTOR:
        changes = {key: wanted[key] for key in ("name", "description", "assignable_by_billing", "built_in", "rank")
                   if current.get(key) != wanted[key]}
        if current.get("features") != wanted["features"]:
            changes["features"] = wanted["features"]
        return changes
    # Feature keys contain dots, so `features` is always written whole (never `$set: {"features.<key>": …}`).
    features = current.get("features") or {}
    missing = {key: value for key, value in wanted["features"].items() if key not in features}
    changes = {"features": {**features, **missing}} if missing else {}
    if not current.get("built_in"):
        changes["built_in"] = True
    if "rank" not in current:
        changes["rank"] = wanted.get("rank", 0)
    return changes


def seed(db, now=None):
    """Seed roles and settings. Returns {"created": [...], "updated": [...], "unchanged": [...], "settings": str}."""
    now = now or utcnow()
    report = {"created": [], "updated": [], "unchanged": [], "settings": "unchanged"}
    for role in seed_roles():
        wanted = role.to_bson()
        wanted["updated_at"] = now
        current = db.roles.find_one({"_id": role.id})
        if current is None:
            result = db.roles.update_one({"_id": role.id}, {"$setOnInsert": wanted}, upsert=True)
            report["created" if result.upserted_id is not None else "unchanged"].append(role.id)
            continue
        changes = _plan(current, wanted)
        if not changes:
            report["unchanged"].append(role.id)
            continue
        changes["updated_at"] = now
        db.roles.update_one({"_id": role.id, "version": current.get("version", 1)},
                            {"$set": changes, "$inc": {"version": 1}})
        report["updated"].append(role.id)

    changed = bool(report["created"] or report["updated"])
    settings = RbacSettings().to_bson()
    result = db.rbac_settings.update_one({"_id": "global"}, {"$setOnInsert": settings}, upsert=True)
    if result.upserted_id is not None:
        report["settings"] = "created"
    elif changed:
        db.rbac_settings.update_one({"_id": "global"}, {"$inc": {"version": 1}})
        report["settings"] = "version bumped"
    return report
