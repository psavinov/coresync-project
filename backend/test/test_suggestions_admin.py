"""Admin API for the suggestion catalogue (I-03.14): CRUD with the importer's validation, import trigger, audit."""
import copy

import pytest

from conftest import auth, insert_user, make_admin
from suggestions import repository
from suggestions.importer import run_import
from test_suggestion_import import RAW, tri

API = "/api/v1/admin/suggestions"


@pytest.fixture
def admin(db):
    run_import(db, copy.deepcopy(RAW))
    repository.clear_cache()
    return make_admin(db)


def test_list_and_read(client, admin):
    res = client.get(f"{API}/values", headers=admin).get_json()
    assert [t["_id"] for t in res["items"]] == ["family", "health"] and res["total"] == 2
    assert client.get(f"{API}/values?q=fam", headers=admin).get_json()["total"] == 1
    assert client.get(f"{API}/goals/family.weekly-dinner", headers=admin).get_json()["value_keys"] == ["family"]
    assert client.get(f"{API}/values/nope", headers=admin).status_code == 404
    assert client.get(f"{API}/widgets", headers=admin).status_code == 404


def test_fix_a_typo_bumps_the_version_keeps_popularity_and_reaches_users(client, db, admin, user, headers):
    db.value_templates.update_one({"_id": "family"}, {"$set": {"popularity": 7}})
    current = client.get(f"{API}/values/family", headers=admin).get_json()
    body = {"category": current["category"], "i18n": current["i18n"]}
    body["i18n"]["en"]["title"] = "Family time"
    res = client.put(f"{API}/values/family", headers=admin, json=body)
    assert res.status_code == 200, res.get_json()
    doc = db.value_templates.find_one({"_id": "family"})
    assert doc["i18n"]["en"]["title"] == "Family time" and doc["version"] == 2 and doc["popularity"] == 7
    entry = db.audit_log.find_one({"action": "suggestion.update"})
    assert entry["before"]["i18n"]["en"]["title"] == "Family en" and entry["after"]["i18n"]["en"]["title"] == "Family time"
    titles = [v["title"] for v in client.get("/suggestions/values?lang=en", headers=headers).get_json()["items"]]
    assert "Family time" in titles


def test_validation_matches_the_importer(client, db, admin):
    family = client.get(f"{API}/values/family", headers=admin).get_json()
    no_ru = {"category": "relationships", "i18n": {"en": family["i18n"]["en"], "es": family["i18n"]["es"]}}
    res = client.put(f"{API}/values/family", headers=admin, json=no_ru)
    assert res.status_code == 400 and "missing ru" in res.get_json()["fields"][0]["message"]
    long_title = copy.deepcopy(family["i18n"])
    long_title["en"]["title"] = "x" * 31
    assert client.put(f"{API}/values/family", headers=admin,
                      json={"category": "relationships", "i18n": long_title}).status_code == 400
    orphan = {"id": "health.sleep", "value_keys": ["ghost"], "i18n": tri(title="Sleep")}
    res = client.post(f"{API}/goals", headers=admin, json=orphan)
    assert res.status_code == 400 and "unknown value 'ghost'" in str(res.get_json())
    same_title = {"id": "kin", "category": "relationships", "i18n": family["i18n"]}
    assert "same as values[family]" in str(client.post(f"{API}/values", headers=admin, json=same_title).get_json())
    assert client.put(f"{API}/values/family", headers=admin, json={**no_ru, "popularity": 99}).get_json()["fields"][0]["rule"] == "managed"
    assert client.put(f"{API}/values/family", headers=admin, json={"id": "other"}).status_code == 400
    assert db.value_templates.find_one({"_id": "family"})["version"] == 1          # nothing written


def test_create_deactivate_and_reactivate(client, db, admin):
    new = {"id": "health.sleep", "value_keys": ["health"], "i18n": tri(title="Sleep well", min="7 hours")}
    res = client.post(f"{API}/goals", headers=admin, json=new)
    assert res.status_code == 201, res.get_json()
    doc = db.goal_templates.find_one({"_id": "health.sleep"})
    assert doc["active"] and doc["version"] == 1 and doc["popularity"] == 0 and doc["horizon"] == "ongoing"
    assert client.post(f"{API}/goals", headers=admin, json=new).get_json()["code"] == "TEMPLATE_EXISTS"
    assert client.delete(f"{API}/goals/health.sleep", headers=admin).status_code == 204
    assert db.goal_templates.find_one({"_id": "health.sleep"})["active"] is False     # never deleted
    assert client.get(f"{API}/goals?active=false", headers=admin).get_json()["total"] == 1
    body = {k: v for k, v in new.items() if k != "id"} | {"active": True}
    assert client.put(f"{API}/goals/health.sleep", headers=admin, json=body).get_json()["active"] is True
    actions = {e["action"] for e in db.audit_log.find({"target_type": "goal"})}
    assert actions == {"suggestion.create", "suggestion.deactivate", "suggestion.update"}


def test_import_trigger(client, db, admin, monkeypatch):
    raw = copy.deepcopy(RAW)
    raw["values"][1]["i18n"]["en"]["description"] = "Body, mind and sleep."
    monkeypatch.setattr("suggestions.importer.load_tree", lambda *a, **k: copy.deepcopy(raw))
    dry = client.post(f"{API}/import", headers=admin, json={"dry_run": True}).get_json()
    assert dry["ok"] and dry["dry_run"] and dry["changes"] == 1
    assert db.audit_log.count_documents({"action": "suggestion.import"}) == 0
    done = client.post(f"{API}/import", headers=admin, json={}).get_json()
    assert done["summary"]["values"]["updated"] == 1
    assert db.audit_log.count_documents({"action": "suggestion.import"}) == 1
    monkeypatch.setattr("suggestions.importer.load_tree", lambda *a, **k: {"values": []})
    assert client.post(f"{API}/import", headers=admin, json={}).status_code == 400


def test_unauthorised_users_get_403(client, db, admin, user, headers):
    from rbac.assignments import grant
    insert_user(db, user_id="m3", email="m3@example.com", email_verified=True, mfa={"enabled": True})
    grant(db, "m3", "moderator", granted_by="t")
    for h in (headers, auth("m3", mfa=True)):
        assert client.get(f"{API}/values", headers=h).status_code == 403
        assert client.put(f"{API}/values/family", headers=h, json={}).status_code == 403
        assert client.post(f"{API}/import", headers=h, json={}).status_code == 403
