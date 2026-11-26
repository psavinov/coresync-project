"""Template models and catalogue validation (I-03.02)."""
import copy

import pytest
from pydantic import ValidationError

from suggestions.models import ActionTemplate, GoalTemplate, ValueTemplate, validate_catalogue


def texts(title, **extra):
    return {lang: {"title": f"{title} {lang}", **extra} for lang in ("en", "ru", "es")}


VALID = {
    "values": [
        {"id": "family", "category": "relationships", "suggested_color": "#e76f51",
         "i18n": texts("Family", description="The people closest to you.", keywords=["home"])},
        {"id": "health", "category": "health", "i18n": texts("Health", description="Body and mind.")},
    ],
    "goals": [
        {"id": "family.weekly-dinner", "value_keys": ["family"], "horizon": "ongoing", "default_weight": 3,
         "tags": ["habit"], "i18n": texts("Weekly dinner", min="Once a month", mid="Every other week", max="Every week")},
        {"id": "health.walk-8000-steps", "value_keys": ["health", "family"], "i18n": texts("Walk 8,000 steps")},
    ],
    "actions": [
        {"id": "family.weekly-dinner.plan-menu", "goal_template_ids": ["family.weekly-dinner"], "target_level": "mid",
         "repeat_rule": "bi-weekly", "duration_minutes": 30,
         "i18n": {lang: {"summary": f"Plan the menu {lang}"} for lang in ("en", "ru", "es")}},
    ],
}


def broken(**changes):
    data = copy.deepcopy(VALID)
    for path, value in changes.items():
        kind, index, *keys = path.split("__")
        node = data[kind][int(index)]
        for key in keys[:-1]:
            node = node[key]
        if value is None:
            node.pop(keys[-1])
        else:
            node[keys[-1]] = value
    return data


def test_a_valid_catalogue_parses():
    catalogue, errors = validate_catalogue(VALID)
    assert errors == []
    assert [v.id for v in catalogue.values] == ["family", "health"]
    assert catalogue.goals[1].value_keys == ["health", "family"]          # many-to-many
    assert catalogue.actions[0].repeat_rule == "bi-weekly"
    assert catalogue.values[0].version == 1 and catalogue.values[0].active is True


@pytest.mark.parametrize("changes, message", [
    ({"values__0__id": "Family"}, "values[Family].id: String should match pattern"),
    ({"values__0__category": "money"}, "values[family].category: Input should be"),
    ({"values__0__i18n__en__title": "x" * 31}, "values[family].i18n.en.title: String should have at most 30 characters"),
    ({"goals__0__i18n__en__title": "x" * 61}, "goals[family.weekly-dinner].i18n.en.title: String should have at most 60"),
    ({"goals__0__i18n__en__max": "x" * 121}, "goals[family.weekly-dinner].i18n.en.max: String should have at most 120"),
    ({"actions__0__i18n__en__summary": "x" * 121}, "actions[family.weekly-dinner.plan-menu].i18n.en.summary: String should have at most 120"),
    ({"goals__0__id": "weekly-dinner"}, "goals[weekly-dinner].id: String should match pattern"),
    ({"goals__0__value_keys": ["famly"]}, "goals[family.weekly-dinner].value_keys: unknown value 'famly'"),
    ({"actions__0__goal_template_ids": ["family.dinner"]}, "unknown goal 'family.dinner'"),
    ({"actions__0__target_level": "stretch"}, "actions[family.weekly-dinner.plan-menu].target_level: Input should be"),
    ({"actions__0__repeat_rule": "hourly"}, "actions[family.weekly-dinner.plan-menu].repeat_rule: Input should be"),
    ({"goals__0__default_weight": 7}, "goals[family.weekly-dinner].default_weight: Input should be less than or equal to 5"),
    ({"values__1__i18n__ru": None}, "values[health].i18n: missing ru"),
    ({"values__1__unexpected": 1}, "values[health].unexpected: Extra inputs are not permitted"),
    ({"values__1__i18n__ru__title": "Family ru"}, "values[health].i18n.ru.title: same as values[family]"),
])
def test_invalid_fixtures_produce_clear_errors(changes, message):
    catalogue, errors = validate_catalogue(broken(**changes))
    assert catalogue is None
    assert any(message in e for e in errors), errors


def test_english_is_always_required_but_drafts_may_skip_other_languages():
    no_en = broken(values__1__i18n__en=None)
    assert any("values[health].i18n: Value error, an `en` text is required" in e for e in validate_catalogue(no_en)[1])
    draft = broken(values__1__i18n__ru=None, values__1__i18n__es=None)
    assert validate_catalogue(draft, required_languages=("en",))[1] == []


def test_duplicate_ids_are_reported():
    data = copy.deepcopy(VALID)
    data["values"].append(copy.deepcopy(data["values"][0]))
    assert "values[family]: duplicate id" in validate_catalogue(data)[1]


def test_models_strip_whitespace_and_reject_blank_titles():
    value = ValueTemplate.model_validate({**VALID["values"][0], "i18n": {"en": {"title": "  Family  ", "description": "x"}}})
    assert value.i18n["en"].title == "Family"
    with pytest.raises(ValidationError):
        GoalTemplate.model_validate({**VALID["goals"][0], "i18n": {"en": {"title": "   "}}})
    with pytest.raises(ValidationError):
        ActionTemplate.model_validate({**VALID["actions"][0], "duration_minutes": 0})
