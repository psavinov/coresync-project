"""In-house feature flags (I-14.08): sticky bucketing, targeting, cache/kill switch, admin API."""
import pytest

from conftest import auth, insert_user, make_admin
from helpers import body
from flags import service
from flags.service import bucket, evaluate_all, evaluate_doc, is_enabled, variant
from rbac.assignments import grant

API = "/api/v1/admin"


def flag(**overrides):
    doc = {"_id": "new_canvas", "type": "bool", "enabled": True, "rollout": 100, "variants": [],
           "default_variant": None, "targeting": {}, "salt": "new_canvas"}
    doc.update(overrides)
    return doc


AB = dict(_id="onboarding", type="variant", variants=[{"key": "a", "weight": 1}, {"key": "b", "weight": 1}],
          default_variant="control", salt="onboarding")


@pytest.fixture(autouse=True)
def fresh_cache(db):
    db.flags.delete_many({})               # start without the rollout flags seeded by migration 0035
    service.CACHE.clear()
    yield
    service.CACHE.clear()


# --- bucketing ---------------------------------------------------------------------------------------------------------

def test_buckets_are_stable_across_runs_and_processes():
    # sha256-based: pinned values guard against an accidental change of the hashing scheme (it would reshuffle users)
    assert (bucket("new_canvas", "u1"), bucket("new_canvas", "u2"), bucket("other", "u1")) == (726, 7741, 1101)
    assert bucket("new_canvas", "u1", "variant:") == 5484
    assert all(0 <= bucket("s", f"user{i}") < 10_000 for i in range(200))


def test_rollout_percentage_is_roughly_right_and_only_grows():
    users = [f"user{i}" for i in range(4000)]
    on = {pct: {u for u in users if evaluate_doc(flag(rollout=pct), u)} for pct in (0, 10, 50, 100)}
    assert len(on[0]) == 0 and len(on[100]) == 4000
    assert 0.08 < len(on[10]) / 4000 < 0.12 and 0.47 < len(on[50]) / 4000 < 0.53
    assert on[10] <= on[50] <= on[100]                                  # raising the rollout never drops anyone


def test_salt_reshuffles():
    users = [f"user{i}" for i in range(1000)]
    a = {u for u in users if evaluate_doc(flag(rollout=50), u)}
    b = {u for u in users if evaluate_doc(flag(rollout=50, salt="v2"), u)}
    assert a != b


def test_variants_split_by_weight_and_dont_move_when_the_rollout_changes():
    users = [f"user{i}" for i in range(4000)]
    full = {u: evaluate_doc(flag(**AB, rollout=100), u) for u in users}
    assert set(full.values()) == {"a", "b"} and 0.46 < list(full.values()).count("a") / 4000 < 0.54
    half = {u: evaluate_doc(flag(**AB, rollout=50), u) for u in users}
    assert {half[u] for u in users} == {"a", "b", "control"}
    assert all(half[u] == full[u] for u in users if half[u] != "control")
    skewed = [evaluate_doc(flag(**{**AB, "variants": [{"key": "a", "weight": 9}, {"key": "b", "weight": 1}]}), u)
              for u in users]
    assert 0.86 < skewed.count("a") / 4000 < 0.94


# --- targeting, anonymous, kill switch ---------------------------------------------------------------------------------

def test_targeting_needs_every_given_rule():
    rules = {"locales": ["ru"], "roles": ["advanced"], "cohorts": ["beta"]}
    doc = flag(targeting=rules)
    assert evaluate_doc(doc, "u1", "ru", {"advanced", "free"}, {"beta"}) is True
    assert evaluate_doc(doc, "u1", "en", {"advanced"}, {"beta"}) is False
    assert evaluate_doc(doc, "u1", "ru", {"free"}, {"beta"}) is False
    assert evaluate_doc(doc, "u1", "ru", {"advanced"}, set()) is False
    assert evaluate_doc(flag(targeting={"cohorts": ["beta"]}), "u1", None, set(), {"beta", "x"}) is True


def test_anonymous_only_sees_full_untargeted_rollouts():
    assert evaluate_doc(flag(), None) is True
    assert evaluate_doc(flag(rollout=99), None) is False
    assert evaluate_doc(flag(targeting={"locales": ["en"]}), None) is False
    assert evaluate_doc(flag(**AB), None) in ("a", "b")


def test_disabled_flag_is_the_default_for_everyone():
    assert evaluate_doc(flag(enabled=False), "u1") is False
    assert evaluate_doc(flag(**AB, enabled=False), "u1") == "control"


def test_service_with_the_database(db, user):
    assert is_enabled("missing", user, db) is False and variant("missing", user, db) is None   # unknown = off
    db.flags.insert_many([flag(), flag(**AB)])
    service.bump_version(db)
    insert_user(db, user_id="u9", email="u9@example.com", language="ru", cohorts=["beta"])
    assert is_enabled("new_canvas", user, db) is True
    assert variant("onboarding", user, db) in ("a", "b") and is_enabled("onboarding", user, db) is False
    db.flags.update_one({"_id": "new_canvas"}, {"$set": {"targeting": {"cohorts": ["beta"]}}})
    assert is_enabled("new_canvas", user, db) is True                     # cached until the version moves
    service.bump_version(db)
    assert is_enabled("new_canvas", user, db) is False
    assert is_enabled("new_canvas", db.users.find_one({"_id": "u9"}), db) is True
    assert set(evaluate_all(user, db)) == {"new_canvas", "onboarding"}


def test_role_targeting_uses_entitlements(db, user):
    db.flags.insert_one(flag(targeting={"roles": ["premium"]}))
    service.bump_version(db)
    assert is_enabled("new_canvas", user, db) is False
    grant(db, "u1", "premium", granted_by="t")
    assert is_enabled("new_canvas", db.users.find_one({"_id": "u1"}), db) is True


# --- admin API ---------------------------------------------------------------------------------------------------------

@pytest.fixture
def admin(db):
    return make_admin(db)


def test_create_validates(client, db, admin):
    post = lambda payload: client.post(f"{API}/flags", headers=admin, json=payload)  # noqa: E731
    assert post({"type": "bool"}).status_code == 400                                       # no key
    assert post({"_id": "Bad Key"}).status_code == 400
    assert post({"_id": "x1", "rollout": 101}).status_code == 400
    assert post({"_id": "x1", "type": "variant", "variants": [{"key": "a", "weight": 1}]}).status_code == 400
    assert post({"_id": "x1", "type": "bool", "default_variant": "a"}).status_code == 400
    assert post({"_id": "x1", "nonsense": 1}).status_code == 400
    assert post({"_id": "x1", "targeting": {"user_ids": ["u1"]}}).status_code == 400       # no personal data in flags
    res = post({"_id": "new_canvas", "enabled": True, "rollout": 10, "description": "New canvas"})
    assert res.status_code == 201
    doc = body(res)
    assert doc["salt"] == "new_canvas" and doc["version"] == 1 and doc["updated_by"] == "user:admin"
    assert post({"_id": "new_canvas"}).get_json()["code"] == "FLAG_EXISTS"
    assert db.audit_log.find_one({"action": "flag.create"})["after"]["rollout"] == 10


def test_kill_switch_applies_on_the_next_request(client, db, admin, user):
    client.post(f"{API}/flags", headers=admin, json={"_id": "new_canvas", "enabled": True, "rollout": 100})
    assert is_enabled("new_canvas", user, db) is True
    res = client.patch(f"{API}/flags/new_canvas", headers=admin, json={"enabled": False})
    assert res.status_code == 200 and body(res)["rollout"] == 100 and body(res)["version"] == 2
    assert is_enabled("new_canvas", user, db) is False                       # version bumped: no stale cache
    entry = db.audit_log.find_one({"action": "flag.update"})
    assert entry["before"]["enabled"] is True and entry["after"]["enabled"] is False


def test_replace_patch_delete_and_evaluate(client, db, admin, user):
    client.post(f"{API}/flags", headers=admin, json={"_id": "onboarding", **{k: v for k, v in AB.items() if k != "_id"},
                                                      "enabled": True, "rollout": 100})
    assert client.put(f"{API}/flags/onboarding", headers=admin, json={"enabled": True, "rollout": 100}).status_code == 200  # bool now
    assert body(client.get(f"{API}/flags/onboarding", headers=admin))["type"] == "bool"
    assert client.put(f"{API}/flags/onboarding", headers=admin, json={"_id": "other"}).status_code == 400
    assert client.patch(f"{API}/flags/nope", headers=admin, json={}).status_code == 404
    ev = body(client.get(f"{API}/flags/onboarding/evaluate?user_id=u1", headers=admin))
    assert ev["value"] is True and ev["bucket"] == bucket("onboarding", "u1") and ev["context"]["roles"] == ["free"]
    assert client.get(f"{API}/flags/onboarding/evaluate?user_id=ghost", headers=admin).status_code == 404
    assert [f["_id"] for f in body(client.get(f"{API}/flags", headers=admin))["items"]] == ["onboarding"]
    assert client.delete(f"{API}/flags/onboarding", headers=admin).status_code == 204
    assert is_enabled("onboarding", user, db) is False
    assert client.delete(f"{API}/flags/onboarding", headers=admin).status_code == 404


def test_user_cohorts(client, db, admin, user):
    res = client.put(f"{API}/users/u1/cohorts", headers=admin, json={"cohorts": ["beta", "beta", "early"]})
    assert body(res)["cohorts"] == ["beta", "early"] and db.users.find_one({"_id": "u1"})["cohorts"] == ["beta", "early"]
    assert client.put(f"{API}/users/u1/cohorts", headers=admin, json={"cohorts": ["Not OK"]}).status_code == 400
    assert client.put(f"{API}/users/ghost/cohorts", headers=admin, json={"cohorts": []}).status_code == 404
    assert db.audit_log.find_one({"action": "user.cohorts"})["after"] == {"cohorts": ["beta", "early"]}
    assert client.put(f"{API}/users/u1/cohorts", headers=auth("u1"), json={"cohorts": []}).status_code == 403
