"""The curated value catalogue in content/suggestions (I-03.01)."""
import unicodedata

from suggestions.content import CONTENT_DIR, load_tree
from suggestions.models import CATEGORIES, validate_catalogue

RAW = load_tree()


def fold(text):
    return unicodedata.normalize("NFKD", text).casefold().replace("-", " ").strip()


def test_catalogue_is_valid_as_an_english_draft():
    catalogue, errors = validate_catalogue(RAW, required_languages=("en",))
    assert errors == []
    assert 110 <= len(catalogue.values) <= 130


def test_every_value_has_a_stable_slug_and_the_folder_matches_its_category():
    for value in RAW["values"]:
        path = RAW["files"][value["id"]]
        assert path.parent.name == value["category"] and path.stem == value["id"]
        assert value["category"] in CATEGORIES
    assert {p.name for p in CONTENT_DIR.iterdir() if p.is_dir()} == set(CATEGORIES)


def test_no_duplicates_case_and_language_insensitive():
    seen = {}
    for value in RAW["values"]:
        names = [value["i18n"]["en"]["title"], value["id"]] + [p["title"] for p in RAW["pending"][value["id"]].values() if p.get("title")]
        for name in {fold(n) for n in names}:
            assert name not in seen or seen[name] == value["id"], f"{value['id']} duplicates {seen[name]} ({name})"
            seen[name] = value["id"]


def test_missing_translations_are_marked_for_translators():
    for value in RAW["values"]:
        pending = RAW["pending"][value["id"]]
        for lang in ("ru", "es"):
            if lang not in value["i18n"]:
                assert lang in pending and pending[lang]["status"], f"{value['id']}: {lang} not marked"


def test_non_life_values_were_dropped():
    ids = {v["id"] for v in RAW["values"]}
    assert not ids & {"profitability", "customer-focus", "synergy", "neat", "efficient", "effective", "clever"}
    assert {"family", "health", "friendship", "courage", "work-life-balance"} <= ids
