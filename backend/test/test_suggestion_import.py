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


def test_cli_dry_run(capsys, monkeypatch, db, app):
    from suggestions import importer
    monkeypatch.setattr("app_factory.create_app", lambda: app)
    assert importer.main(["--dry-run", "--draft"]) == 0
    assert "dry run:" in capsys.readouterr().out
    assert importer.main(["--dry-run"]) == 1                          # RU/ES missing: refused
    assert "Import refused" in capsys.readouterr().err


def test_migration_seeds_templates_and_default_values_serves_them(db, client, monkeypatch):
    import importlib
    migration = importlib.import_module("migrations.versions.0011_suggestion_templates")
    monkeypatch.setenv("SUGGESTIONS_SEED", "1")
    migration.up(db)
    assert db.value_templates.count_documents({"active": True}) >= 110
    migration.up(db)                                                    # idempotent
    assert db.value_templates.find_one({"_id": "family"})["version"] == 1

    resp = client.get("/default_values")
    assert resp.status_code == 200 and resp.headers["Deprecation"] == "true"
    assert "successor-version" in resp.headers["Link"]
    family = next(v for v in resp.get_json() if v["_id"] == "family")
    assert family["title"] == "Family" and family["description"] and "keywords" in family
    db.value_templates.update_one({"_id": "family"}, {"$set": {"active": False}})
    assert "family" not in {v["_id"] for v in client.get("/default_values").get_json()}


def test_default_values_falls_back_to_the_legacy_collection_before_migration(db, client):
    db.default_values.insert_one({"_id": "d1", "title": "Family", "description": "x"})
    assert client.get("/default_values").get_json() == [{"_id": "d1", "title": "Family", "description": "x"}]


def test_an_empty_content_tree_is_refused_so_nothing_is_deactivated(db, tmp_path):
    run_import(db, copy.deepcopy(RAW))
    result = run_import(db, {"values": [], "goals": [], "actions": []})
    assert not result["ok"] and "SUGGESTIONS_CONTENT_DIR" in result["errors"][0]
    assert db.value_templates.count_documents({"active": True}) == 2
    assert load_tree(tmp_path) == {"values": [], "goals": [], "actions": [], "files": {}, "pending": {}}
