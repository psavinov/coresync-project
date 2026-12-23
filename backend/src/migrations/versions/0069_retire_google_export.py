"""Google Calendar export removed (I-15.15, 2026-12-23): the plan feature `actions.google_calendar` leaves every role
(admin-edited ones too) and `google` leaves the actions. The calendar feed replaces it. Idempotent."""
from rbac.seed import seed as seed_roles
from rbac.service import bump_global_version

FEATURE = "actions.google_calendar"


def up(db):
    for role in db.roles.find({}, {"features": 1}):
        features = role.get("features") or {}
        if FEATURE in features:   # feature keys contain dots: written whole
            db.roles.update_one({"_id": role["_id"]},
                                {"$set": {"features": {k: v for k, v in features.items() if k != FEATURE}}})
    seed_roles(db)
    bump_global_version(db)
    db.actions.update_many({"google": {"$exists": True}}, {"$unset": {"google": ""}})


def down(db):
    """The flag only said "an event was created once"; there is nothing to put back."""
