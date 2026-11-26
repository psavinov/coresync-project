"""Reusable validated field types (BE-13)."""
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints

from util.time_util import parse_timezone

# Canonical recurrence rule names, plus spellings the FE has used (FE-02).
REPEAT_RULES = ("daily", "weekly", "bi-weekly", "monthly", "yearly")
REPEAT_RULE_ALIASES = {"biweekly": "bi-weekly", "biWeekly": "bi-weekly", "bi_weekly": "bi-weekly"}

GENDERS = ("male", "female", "other", "preferNotToSay")
AGE_RANGES = ("0-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+")


def normalize_repeat_rule(value):
    if isinstance(value, str):
        return REPEAT_RULE_ALIASES.get(value, value)
    return value


def _blank_to_none(value):
    return None if isinstance(value, str) and not value.strip() else value


def _valid_timezone(value):
    if value is not None and parse_timezone(value) is None:
        raise ValueError("unknown timezone")
    return value


Weight = Annotated[int, Field(ge=1, le=5)]
HexColor = Annotated[str, StringConstraints(pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$")]
# I-03.05: links to suggestion templates (`family`, `family.weekly-dinner`, `family.weekly-dinner.plan-menu`).
TemplateKey = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[a-z0-9]+(?:-[a-z0-9]+)*){0,2}$", max_length=150)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
ShortText = Annotated[str, StringConstraints(max_length=200)]
LongText = Annotated[str, StringConstraints(max_length=2000)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254,
                                         pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
ActionType = Literal["min", "mid", "max"]
RepeatRule = Annotated[Literal[REPEAT_RULES], BeforeValidator(normalize_repeat_rule)]
Gender = Annotated[Optional[Literal[GENDERS]], BeforeValidator(_blank_to_none)]
AgeRange = Annotated[Optional[Literal[AGE_RANGES]], BeforeValidator(_blank_to_none)]
Timezone = Annotated[Optional[str], BeforeValidator(_blank_to_none), AfterValidator(_valid_timezone)]
# UI and email language (plans/11 I-01.05)
LANGUAGES = ("en", "ru", "es")
Language = Literal[LANGUAGES]

# Colour theme; "system" follows prefers-color-scheme (plans/09 §9.7.5, I-09.19)
THEMES = ("light", "dark", "system")
Theme = Literal[THEMES]
