"""Default role seeding (I-07.04): matrix, idempotency, admin edits survive."""
import pytest

from rbac.features import FEATURES
from rbac.models import BUILT_IN_ROLES, Role
from rbac.seed import ROLE_MATRIX, SEED_ACTOR, seed
from scripts import seed_roles


@pytest.fixture
def empty(db):
    """The `db` fixture has run every migration (0031 seeds); start from no roles instead."""
    db.roles.delete_many({})
    db.rbac_settings.delete_many({})
    return db


@pytest.fixture
def seeded(empty):
    seed(empty)
    return empty


def features(db, role):
    return db.roles.find_one({"_id": role})["features"]


def test_creates_every_built_in_role_and_settings(empty):
    db = empty
    report = seed(db)
    assert sorted(report["created"]) == sorted(BUILT_IN_ROLES)
    assert report["settings"] == "created"
    assert db.rbac_settings.find_one({"_id": "global"}) == {"_id": "global", "default_role": "free", "version": 1}
    for doc in db.roles.find():
        Role(**doc)                                                   # stored docs validate against the registry
        assert doc["built_in"] is True and doc["updated_by"] == SEED_ACTOR and doc["version"] == 1


def test_matrix_matches_the_plan(seeded):
    free, advanced, premium = (features(seeded, r) for r in ("free", "advanced", "premium"))
    assert free["values.max"] == {"limit": 10} and advanced["values.max"] == {"limit": 25}
    assert premium["values.max"] == {"limit": None}                  # unlimited
    assert free["reports.compare"] == {"enabled": False} and advanced["reports.compare"] == {"enabled": True}
    assert free["social.invites_per_week"] == {"limit": 1} and premium["social.invites_per_week"] == {"limit": 30}
    assert free["suggestions.ai"] == {"enabled": False} and premium["suggestions.ai"] == {"enabled": True}
    assert set(free) == set(advanced) == set(premium) <= set(FEATURES)
    assert features(seeded, "admin") == {"moderation.access": {"enabled": True}, "admin.access": {"enabled": True}}
    assert features(seeded, "moderator") == {"moderation.access": {"enabled": True}}
    billable = {d["_id"] for d in seeded.roles.find({"assignable_by_billing": True})}
    assert billable == {"advanced", "premium"}


def test_running_twice_is_a_no_op(seeded):
    before = list(seeded.roles.find()), seeded.rbac_settings.find_one()
    report = seed(seeded)
    assert report == {"created": [], "updated": [], "unchanged": list(ROLE_MATRIX), "settings": "unchanged"}
    assert (list(seeded.roles.find()), seeded.rbac_settings.find_one()) == before


def test_admin_edits_survive_and_only_new_features_are_added(seeded):
    edited = {k: v for k, v in features(seeded, "free").items() if k != "reports.compare"}
    edited["values.max"] = {"limit": 12}
    seeded.roles.update_one({"_id": "free"}, {"$set": {"features": edited, "name": "Basic", "updated_by": "admin:u1"}})
    report = seed(seeded)
    assert report["updated"] == ["free"]
    doc = seeded.roles.find_one({"_id": "free"})
    assert doc["name"] == "Basic" and doc["features"]["values.max"] == {"limit": 12}        # kept
    assert doc["features"]["reports.compare"] == {"enabled": False}                              # missing → added
    assert doc["updated_by"] == "admin:u1" and doc["version"] == 2
    assert seeded.rbac_settings.find_one()["version"] == 2                                    # caches invalidated
    assert seed(seeded)["updated"] == []


def test_seed_owned_roles_follow_matrix_changes(seeded, monkeypatch):
    monkeypatch.setitem(ROLE_MATRIX["advanced"]["features"], "values.max", {"limit": 30})
    assert seed(seeded)["updated"] == ["advanced"]
    assert features(seeded, "advanced")["values.max"] == {"limit": 30}


def test_custom_roles_and_settings_are_untouched(seeded):
    seeded.roles.insert_one({"_id": "beta", "name": "Beta", "features": {}, "updated_by": "admin:u1", "version": 3})
    seeded.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": "beta"}})
    seed(seeded)
    assert seeded.roles.find_one({"_id": "beta"})["version"] == 3
    assert seeded.rbac_settings.find_one()["default_role"] == "beta"


def test_migration_seeds(db):
    assert db.schema_migrations.find_one({"_id": "0031_seed_roles"})        # the fixture ran every migration
    assert db.roles.count_documents({}) == len(BUILT_IN_ROLES)


def test_cli(empty):
    db = empty
    lines = []
    assert seed_roles.main([], db=db, out=lines.append) == 0
    assert lines[0].startswith("created: free, advanced") and lines[-1] == "settings: created"
    lines.clear()
    seed_roles.main([], db=db, out=lines.append)
    assert lines[0] == "created: -"


def test_plan_prices_migration_updates_seed_owned_descriptions_only(seeded):
    """B-045: paid tiers show the deck's prices; migration 0058 rewrites old descriptions but keeps admin edits."""
    import importlib
    db = seeded
    assert ROLE_MATRIX["advanced"]["description"] == "Paid tier ($2.99 a month)."
    assert ROLE_MATRIX["premium"]["description"] == "Paid tier ($7.99 a month)."
    db.roles.update_one({"_id": "advanced"}, {"$set": {"description": "Paid tier ($0.99)."}})
    db.roles.update_one({"_id": "premium"}, {"$set": {"description": "Our own text", "updated_by": "admin-1"}})
    importlib.import_module("migrations.versions.0058_plan_prices").up(db)
    assert db.roles.find_one({"_id": "advanced"})["description"] == "Paid tier ($2.99 a month)."
    assert db.roles.find_one({"_id": "premium"})["description"] == "Our own text"
