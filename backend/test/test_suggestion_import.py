"""Suggestions import (I-03.03): validated, idempotent, never deletes."""
import copy

from suggestions.content import load_tree
from suggestions.importer import run_import


def tri(**fields):
    return {lang: {k: f"{v} {lang}" for k, v in fields.items()} for lang in ("en", "ru", "es")}


RAW = {
    "values": [
        {"id": "family", "category": "relationships", "i18n": {l: {**t, "keywords": ["home"]} for l, t in tri(title="Family", description="Close people.").items()}},
        {"id": "health", "category": "health", "i18n": tri(title="Health", description="Body and mind.")},
    ],
    "goals": [{"id": "family.weekly-dinner", "value_keys": ["family"], "i18n": tri(title="Weekly dinner", min="Monthly")}],
    "actions": [{"id": "family.weekly-dinner.plan-menu", "goal_template_ids": ["family.weekly-dinner"],
                 "target_level": "mid", "repeat_rule": "weekly", "i18n": tri(summary="Plan the menu")}],
}


def changes(result):
    return {kind: {k: v for k, v in counts.items() if v and k != "unchanged"} for kind, counts in result["summary"].items()}


def test_first_import_creates_everything_and_the_second_run_reports_zero_changes(db):
    first = run_import(db, copy.deepcopy(RAW))
    assert first["ok"] and first["changes"] == 4
    assert changes(first) == {"values": {"created": 2}, "goals": {"created": 1}, "actions": {"created": 1}}
    family = db.value_templates.find_one({"_id": "family"})
    assert family["version"] == 1 and family["popularity"] == 0 and family["active"] is True
    assert family["i18n"]["ru"]["title"] == "Family ru"
    assert db.action_templates.find_one()["repeat_rule"] == "weekly"

    second = run_import(db, copy.deepcopy(RAW))
    assert second["ok"] and second["changes"] == 0
    assert second["summary"]["values"]["unchanged"] == 2
    assert db.value_templates.find_one({"_id": "family"})["version"] == 1


def test_a_changed_template_gets_a_new_version_and_popularity_is_kept(db):
    run_import(db, copy.deepcopy(RAW))
    db.value_templates.update_one({"_id": "family"}, {"$set": {"popularity": 42}})
    raw = copy.deepcopy(RAW)
    raw["values"][0]["i18n"]["en"]["description"] = "The people closest to you."
    result = run_import(db, raw)
    assert changes(result) == {"values": {"updated": 1}, "goals": {}, "actions": {}}
    family = db.value_templates.find_one({"_id": "family"})
    assert family["version"] == 2 and family["popularity"] == 42
    assert family["i18n"]["en"]["description"] == "The people closest to you."


def test_removed_ids_are_deactivated_not_deleted_and_come_back_when_restored(db):
    run_import(db, copy.deepcopy(RAW))
    raw = copy.deepcopy(RAW)
    raw["values"].pop(1)
    result = run_import(db, raw)
    assert result["summary"]["values"]["deactivated"] == 1
    health = db.value_templates.find_one({"_id": "health"})
    assert health["active"] is False and health["version"] == 2
    assert run_import(db, raw)["changes"] == 0                          # already inactive: no repeat bumps
    back = run_import(db, copy.deepcopy(RAW))
    assert back["summary"]["values"]["updated"] == 1
    assert db.value_templates.find_one({"_id": "health"})["active"] is True


def test_reference_and_validation_errors_abort_before_any_write(db):
    raw = copy.deepcopy(RAW)
    raw["goals"][0]["value_keys"] = ["famly"]
    raw["actions"][0]["i18n"]["en"]["summary"] = "x" * 200
    result = run_import(db, raw)
    assert not result["ok"]
    assert "goals[family.weekly-dinner].value_keys: unknown value 'famly'" in result["errors"]
    assert any("summary: String should have at most 120" in e for e in result["errors"])
    assert db.value_templates.count_documents({}) == 0


def test_dry_run_reports_the_diff_without_writing(db):
    result = run_import(db, copy.deepcopy(RAW), dry_run=True)
    assert result["ok"] and result["changes"] == 4
    assert db.value_templates.count_documents({}) == 0


def test_publishing_requires_all_languages_but_drafts_may_be_english_only(db):
    raw = copy.deepcopy(RAW)
    for item in raw["values"]:
        item["i18n"] = {"en": item["i18n"]["en"]}
    assert not run_import(db, raw)["ok"]
    assert run_import(db, raw, required_languages=("en",))["ok"]


def test_the_repository_content_imports_as_a_draft(db):
    result = run_import(db, load_tree(), required_languages=("en",), dry_run=True)
    assert result["ok"], result["errors"][:5]
    assert result["summary"]["values"]["created"] >= 110


def test_cli_dry_run(capsys, monkeypatch, db, app, tmp_path):
    from suggestions import importer
    monkeypatch.setattr("app_factory.create_app", lambda: app)
    assert importer.main(["--dry-run"]) == 0                          # the repo content has EN, RU and ES
    assert "dry run:" in capsys.readouterr().out
    (tmp_path / "health").mkdir()                                     # an EN-only draft is refused without --draft
    (tmp_path / "health" / "sleep.yaml").write_text(
        "value: {id: sleep, category: health, suggested_color: '#2a9d8f', i18n: {en: {title: Sleep, description: Rest well.}}}\ngoals: []\n")
    assert importer.main(["--dry-run", "--content", str(tmp_path)]) == 1
    assert "Import refused" in capsys.readouterr().err
    assert importer.main(["--dry-run", "--draft", "--content", str(tmp_path)]) == 0


def test_migration_seeds_templates(db, monkeypatch):
    import importlib
    migration = importlib.import_module("migrations.versions.0011_suggestion_templates")
    monkeypatch.setenv("SUGGESTIONS_SEED", "1")
    migration.up(db)
    assert db.value_templates.count_documents({"active": True}) >= 110
    migration.up(db)                                                    # idempotent
    assert db.value_templates.find_one({"_id": "family"})["version"] == 1



def test_an_empty_content_tree_is_refused_so_nothing_is_deactivated(db, tmp_path):
    run_import(db, copy.deepcopy(RAW))
    result = run_import(db, {"values": [], "goals": [], "actions": []})
    assert not result["ok"] and "SUGGESTIONS_CONTENT_DIR" in result["errors"][0]
    assert db.value_templates.count_documents({"active": True}) == 2
    assert load_tree(tmp_path) == {"values": [], "goals": [], "actions": [], "files": {}, "pending": {}}


def _seed_templates(db):
    run_import(db, copy.deepcopy(RAW))


def test_value_goal_action_creation_validates_template_links(db, client, headers):
    _seed_templates(db)
    value = {"title": "Family", "weight": 3, "color": "#ff0000", "custom": False, "template_key": "family"}
    resp = client.post("/users/u1/values", headers=headers, json=value)
    assert resp.status_code == 200 and resp.get_json()["template_key"] == "family"
    bad = client.post("/users/u1/values", headers=headers, json={**value, "title": "Other", "template_key": "nope"})
    assert bad.status_code == 400 and bad.get_json()["code"] == "UNKNOWN_TEMPLATE"
    db.value_templates.update_one({"_id": "health"}, {"$set": {"active": False}})
    inactive = client.post("/users/u1/values", headers=headers, json={**value, "title": "Health", "template_key": "health"})
    assert inactive.status_code == 400
    value_id = resp.get_json()["_id"]

    goal = {"title": "Weekly dinner", "weight": 3, "value_id": value_id, "template_id": "family.weekly-dinner"}
    g = client.post("/users/u1/goals", headers=headers, json=goal)
    assert g.status_code == 200 and g.get_json()["template_id"] == "family.weekly-dinner"
    assert client.post("/users/u1/goals", headers=headers, json={**goal, "template_id": "family.nope"}).status_code == 400
    action = {"goal_id": g.get_json()["_id"], "summary": "Plan", "type": "mid", "repeat": False, "notify": False,
              "google": False, "start_date": "2024-05-10T09:00:00", "end_date": "2024-05-10T10:00:00",
              "template_id": "family.weekly-dinner.plan-menu"}
    a = client.post("/users/u1/actions", headers=headers, json=action)
    assert a.status_code == 200 and a.get_json()["template_id"] == "family.weekly-dinner.plan-menu"

    patched = client.patch(f"/users/u1/values/{value_id}", headers=headers, json={"template_key": None})
    assert patched.status_code == 200 and patched.get_json()["template_key"] is None
    assert client.patch(f"/users/u1/values/{value_id}", headers=headers, json={"template_key": "nope"}).status_code == 400


def test_template_key_backfill_matches_any_language_and_is_idempotent(db):
    import importlib
    from helpers import value_doc
    _seed_templates(db)
    db.values.insert_many([
        value_doc(_id="v1", title="  family EN "),         # the EN title, other case and spaces
        value_doc(_id="v2", title="Health ru"),            # a RU title
        value_doc(_id="v3", title="Kite surfing", custom=True),
        value_doc(_id="v4", title="Family", template_key="family"),
    ])
    migration = importlib.import_module("migrations.versions.0012_value_template_keys")
    assert migration.up(db) == {"matched": 2, "unmatched": 1}
    assert db.values.find_one({"_id": "v1"})["template_key"] == "family"
    assert db.values.find_one({"_id": "v2"})["template_key"] == "health"
    v3 = db.values.find_one({"_id": "v3"})
    assert v3.get("template_key") is None and v3["custom"] is True
    assert migration.up(db) == {"matched": 0, "unmatched": 1}


def test_migration_0024_drops_default_values(db):
    import importlib
    db.default_values.insert_one({"_id": "d1", "title": "Family"})
    migration = importlib.import_module("migrations.versions.0024_drop_default_values")
    migration.up(db)
    assert "default_values" not in db.list_collection_names()
    migration.down(db)                                                  # no-op, must not fail


def test_the_catalogue_is_served_in_russian_and_spanish(db, client, monkeypatch):
    import importlib
    monkeypatch.setenv("SUGGESTIONS_SEED", "1")
    importlib.import_module("migrations.versions.0011_suggestion_templates").up(db)
    for lang, query, title in (("ru", "семья", "Семья"), ("es", "familia", "Familia"), ("es", "salud", "Salud")):
        body = client.get(f"/api/v1/suggestions/values?lang={lang}&q={query}").get_json()
        assert body["lang"] == lang and title in [item["title"] for item in body["items"]], (lang, body)
    total = db.value_templates.count_documents({"active": True})
    assert db.value_templates.count_documents({"i18n.ru.title": {"$exists": True}, "i18n.es.title": {"$exists": True}}) == total
