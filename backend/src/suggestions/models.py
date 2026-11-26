"""Value / goal / action templates for the suggestions engine (I-03.02, plans/03 §3.3).

Content lives in `content/suggestions/<category>/<value>.yaml` and is loaded by the import script (I-03.03);
these models are the single source of the rules it enforces:
  * ids are lowercase slugs, dotted by level: `family`, `family.weekly-dinner`, `family.weekly-dinner.plan-menu`;
  * every text has an `en` version; `required_languages` (en, ru, es by default) must all be present to publish;
  * length limits keep texts fitting the cards (plan 1 §1.4): value title ≤ 30, goal title ≤ 60,
    targets and action summaries ≤ 120;
  * references resolve: goals → values, actions → goals.
"""
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, field_validator

from db.model.types import HexColor, RepeatRule

LANGUAGES = ("en", "ru", "es")
CATEGORIES = ("relationships", "health", "growth", "career", "finance", "community", "spirit", "fun")

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
ValueId = Annotated[str, StringConstraints(pattern=rf"^{SLUG}$", max_length=40)]
GoalId = Annotated[str, StringConstraints(pattern=rf"^{SLUG}\.{SLUG}$", max_length=100)]
ActionId = Annotated[str, StringConstraints(pattern=rf"^{SLUG}\.{SLUG}\.{SLUG}$", max_length=150)]
Lang = Literal["en", "ru", "es"]


def _text(max_length, min_length=1):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ValueTexts(_Strict):
    title: _text(30)
    description: _text(200)
    keywords: list[_text(40)] = Field(default_factory=list, max_length=12)


class GoalTexts(_Strict):
    title: _text(60)
    min: Optional[_text(120)] = None
    mid: Optional[_text(120)] = None
    max: Optional[_text(120)] = None


class ActionTexts(_Strict):
    summary: _text(120)


def _needs_english(texts):
    if "en" not in texts:
        raise ValueError("an `en` text is required")
    return texts


class _Template(_Strict):
    popularity: int = Field(default=0, ge=0)
    active: bool = True
    version: int = Field(default=1, ge=1)

    def missing_languages(self, required=LANGUAGES):
        return [lang for lang in required if lang not in self.i18n]


class ValueTemplate(_Template):
    id: ValueId
    category: Literal[CATEGORIES]
    i18n: dict[Lang, ValueTexts]
    suggested_color: Optional[HexColor] = None

    _en = field_validator("i18n")(classmethod(lambda cls, v: _needs_english(v)))


class GoalTemplate(_Template):
    id: GoalId
    value_keys: list[ValueId] = Field(min_length=1)
    horizon: Literal["ongoing", "1y", "3m"] = "ongoing"
    default_weight: int = Field(default=3, ge=1, le=5)
    tags: list[Annotated[str, StringConstraints(pattern=rf"^{SLUG}$")]] = Field(default_factory=list)
    i18n: dict[Lang, GoalTexts]

    _en = field_validator("i18n")(classmethod(lambda cls, v: _needs_english(v)))


class ActionTemplate(_Template):
    id: ActionId
    goal_template_ids: list[GoalId] = Field(min_length=1)
    target_level: Literal["min", "mid", "max"]
    repeat_rule: Optional[RepeatRule] = None
    duration_minutes: Optional[int] = Field(default=None, ge=1, le=1440)
    i18n: dict[Lang, ActionTexts]

    _en = field_validator("i18n")(classmethod(lambda cls, v: _needs_english(v)))


class Catalogue(BaseModel):
    values: list[ValueTemplate] = Field(default_factory=list)
    goals: list[GoalTemplate] = Field(default_factory=list)
    actions: list[ActionTemplate] = Field(default_factory=list)


def _format(prefix, exc):
    out = []
    for e in exc.errors():
        where = ".".join(str(p) for p in e["loc"])
        out.append(f"{prefix}{'.' + where if where else ''}: {e['msg']}")
    return out


def validate_catalogue(raw, required_languages=LANGUAGES):
    """(Catalogue | None, [error strings]). `raw` = {"values": [...], "goals": [...], "actions": [...]} of dicts.

    Errors name the template and field, e.g. "goals[family.dinner].value_keys: unknown value 'famly'".
    `required_languages=("en",)` accepts drafts that are not translated yet.
    """
    errors, parsed = [], {"values": [], "goals": [], "actions": []}
    models = {"values": ValueTemplate, "goals": GoalTemplate, "actions": ActionTemplate}
    for kind, model in models.items():
        seen = set()
        for index, item in enumerate(raw.get(kind) or []):
            label = f"{kind}[{item.get('id', index) if isinstance(item, dict) else index}]"
            try:
                template = model.model_validate(item)
            except ValidationError as exc:
                errors.extend(_format(label, exc))
                continue
            if template.id in seen:
                errors.append(f"{label}: duplicate id")
                continue
            seen.add(template.id)
            missing = template.missing_languages(required_languages)
            if missing:
                errors.append(f"{label}.i18n: missing {', '.join(missing)}")
            parsed[kind].append(template)

    value_ids = {v.id for v in parsed["values"]}
    goal_ids = {g.id for g in parsed["goals"]}
    for goal in parsed["goals"]:
        for key in goal.value_keys:
            if key not in value_ids:
                errors.append(f"goals[{goal.id}].value_keys: unknown value '{key}'")
    for action in parsed["actions"]:
        for gid in action.goal_template_ids:
            if gid not in goal_ids:
                errors.append(f"actions[{action.id}].goal_template_ids: unknown goal '{gid}'")
    titles = {}
    for value in parsed["values"]:
        for lang, texts in value.i18n.items():
            key = (lang, texts.title.casefold())
            if key in titles:
                errors.append(f"values[{value.id}].i18n.{lang}.title: same as values[{titles[key]}]")
            titles.setdefault(key, value.id)
    return (None if errors else Catalogue(**parsed)), errors
