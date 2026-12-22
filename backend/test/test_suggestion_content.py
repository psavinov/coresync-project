"""The curated value catalogue in content/suggestions (I-03.01)."""
import re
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


def test_full_catalogue_is_valid_in_every_language():
    _, errors = validate_catalogue(RAW)
    assert errors == []


def test_every_value_has_ten_goals_with_five_actions_covering_all_levels():
    """Content waves 1–3 (I-03.16, I-03.17): full coverage, EN/RU/ES everywhere."""
    goals_by_value = {}
    for goal in RAW["goals"]:
        for key in goal["value_keys"]:
            goals_by_value.setdefault(key, []).append(goal)
    actions_by_goal = {}
    for action in RAW["actions"]:
        for gid in action["goal_template_ids"]:
            actions_by_goal.setdefault(gid, []).append(action)
    for value in RAW["values"]:
        goals = goals_by_value.get(value["id"], [])
        assert len(goals) == 10, f"{value['id']}: {len(goals)} goals"
        for goal in goals:
            assert set(goal["i18n"]) >= {"en", "ru", "es"}, goal["id"]
            actions = actions_by_goal.get(goal["id"], [])
            assert len(actions) == 5, f"{goal['id']}: {len(actions)} actions"
            assert {a["target_level"] for a in actions} == {"min", "mid", "max"}, goal["id"]
            for action in actions:
                assert set(action["i18n"]) >= {"en", "ru", "es"}, action["id"]


QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”|«[^»]*»|(?<!\w)'.*?'(?!\w)|‘[^’]*’")
SECOND_PERSON = {
    "en": re.compile(r"(?<!-)\b(you|your|yours|yourself|yourselves)\b(?!-)", re.I),
    "ru": re.compile(r"(?<![а-яё])(вы|вас|вам|вами|ваш\w*|ты|тебя|тебе|тобой|твой|твоя|твоё|твои|твоего|твоей|твоих)(?![а-яё])",
                     re.I),
    "es": re.compile(r"\b(tú|tu|tus|te|ti|contigo|tuy[oa]s?|vuestr[oa]s?|os)\b|\w(áis|éis)\b", re.I),
}


def test_goal_and_action_texts_speak_as_the_user():
    """I-03.20: accepted ideas become the user's own goals and actions, so they read in the first person
    ("Write where I want to be"), never as advice to "you"; quoted speech ('you've changed my mind') is allowed."""
    found = []
    items = [(g["id"], g["i18n"], ("title", "min", "mid", "max")) for g in RAW["goals"]]
    items += [(a["id"], a["i18n"], ("summary",)) for a in RAW["actions"]]
    for item_id, i18n, fields in items:
        for lang, pattern in SECOND_PERSON.items():
            for field in fields:
                text = QUOTED.sub(" ", (i18n.get(lang) or {}).get(field) or "").replace("thank you", "thanks")
                if pattern.search(text):
                    found.append(f"{item_id} {lang}.{field}: {i18n[lang][field]}")
    assert found == []


def test_non_life_values_were_dropped():
    ids = {v["id"] for v in RAW["values"]}
    assert not ids & {"profitability", "customer-focus", "synergy", "neat", "efficient", "effective", "clever"}
    assert {"family", "health", "friendship", "courage", "work-life-balance"} <= ids
