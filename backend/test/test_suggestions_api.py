"""Localized values catalogue API (I-03.06)."""
import copy

import pytest

from suggestions import repository
from suggestions.importer import run_import

RAW = {"values": [
    {"id": "family", "category": "relationships", "i18n": {
        "en": {"title": "Family", "description": "The people closest to you.", "keywords": ["home", "kinship"]},
        "ru": {"title": "Семья", "description": "Самые близкие люди.", "keywords": ["дом", "родство"]}}},
    {"id": "health", "category": "health", "popularity": 0, "i18n": {
        "en": {"title": "Health", "description": "Body and mind in good shape.", "keywords": ["fitness"]},
        "es": {"title": "Salud", "description": "Cuerpo y mente en forma.", "keywords": ["bienestar"]}}},
    {"id": "home-life", "category": "relationships", "i18n": {
        "en": {"title": "Home life", "description": "A calm, cosy place to live.", "keywords": ["family"]}}},
], "goals": [], "actions": []}


@pytest.fixture
def catalogue(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    return db


def items(resp):
    assert resp.status_code == 200
    return resp.get_json()["items"]


def test_lists_active_values_in_the_requested_language_with_english_fallback(client, catalogue):
    ru = client.get("/suggestions/values?lang=ru").get_json()
    assert ru["lang"] == "ru"
    by_key = {i["key"]: i for i in ru["items"]}
    assert by_key["family"]["title"] == "Семья" and by_key["family"]["lang"] == "ru"
    assert by_key["health"]["title"] == "Health" and by_key["health"]["lang"] == "en"      # no RU yet: EN
    assert set(by_key["family"]) == {"key", "category", "title", "description", "keywords", "suggested_color", "lang"}
    assert client.get("/suggestions/values?lang=xx").get_json()["lang"] == "en"
    es = {i["key"]: i["title"] for i in items(client.get("/suggestions/values", headers={"Accept-Language": "es-ES,es;q=0.9"}))}
    assert es["health"] == "Salud" and es["family"] == "Family"


def test_search_in_russian_keywords_and_titles(client, catalogue):
    assert [i["key"] for i in items(client.get("/suggestions/values?lang=ru&q=родство"))] == ["family"]
    assert [i["key"] for i in items(client.get("/suggestions/values?lang=ru&q=сем"))] == ["family"]
    assert [i["key"] for i in items(client.get("/suggestions/values?lang=ru&q=fitness"))] == ["health"]   # EN fallback
    assert items(client.get("/suggestions/values?lang=ru&q=zzz")) == []


def test_search_ranks_title_matches_above_keywords_and_filters_by_category(client, catalogue):
    assert [i["key"] for i in items(client.get("/suggestions/values?q=family"))] == ["family", "home-life"]
    assert [i["key"] for i in items(client.get("/suggestions/values?category=health"))] == ["health"]
    assert client.get("/suggestions/values?category=money").status_code == 400


def test_one_template_and_404(client, catalogue):
    resp = client.get("/api/v1/suggestions/values/family?lang=ru")
    assert resp.status_code == 200 and resp.get_json()["description"] == "Самые близкие люди."
    missing = client.get("/suggestions/values/nope")
    assert missing.status_code == 404 and missing.get_json()["code"] == "NOT_FOUND"


def test_caching_headers_etag_and_invalidation_by_catalogue_version(client, catalogue):
    first = client.get("/suggestions/values?lang=en")
    assert first.headers["Cache-Control"] == "public, max-age=3600" and first.headers["ETag"]
    again = client.get("/suggestions/values?lang=en", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304 and again.get_data() == b""
    assert client.get("/suggestions/values?lang=ru").headers["ETag"] != first.headers["ETag"]

    raw = copy.deepcopy(RAW)
    raw["values"][1]["i18n"]["en"]["title"] = "Wellbeing"
    run_import(catalogue, raw, required_languages=("en",))
    changed = client.get("/suggestions/values?lang=en", headers={"If-None-Match": first.headers["ETag"]})
    assert changed.status_code == 200 and "Wellbeing" in {i["title"] for i in changed.get_json()["items"]}


def test_inactive_templates_are_hidden(client, catalogue):
    raw = copy.deepcopy(RAW)
    raw["values"].pop(2)
    run_import(catalogue, raw, required_languages=("en",))
    assert "home-life" not in {i["key"] for i in items(client.get("/suggestions/values"))}
    assert client.get("/suggestions/values/home-life").status_code == 404
