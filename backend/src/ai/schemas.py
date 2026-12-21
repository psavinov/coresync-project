"""Output schemas per use case (I-16.01, plans/16 §16.2 "Short and kind"): JSON with length limits.

Every provider's raw output is validated here; unknown fields, missing fields and over-long text are errors, so a
model can't smuggle extra content into the UI. References to the user's data use the context aliases
(`value_ref`, `goal_ref`, …); `service` maps them back to real ids.
"""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Sentence = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
Ref = Annotated[str, StringConstraints(pattern=r"^[VGA][0-9]{1,3}$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Levels(_Strict):
    min: Short
    mid: Short
    max: Short


class DraftAction(_Strict):
    summary: Short
    target_level: Literal["min", "mid", "max"]


class GoalSharpening(_Strict):
    """Use case 1: a vague goal → measurable minimum / target / stretch and up to 3 starter actions."""
    title: Short
    levels: Levels
    actions: list[DraftAction] = Field(max_length=3)
    note: Sentence | None = None


class DraftGoal(_Strict):
    title: Short
    levels: Levels
    actions: list[DraftAction] = Field(default_factory=list, max_length=2)


class CustomValueIdeas(_Strict):
    """Use case 2: goal ideas with starter actions for a custom value the catalogue doesn't cover (I-16.07)."""
    value_ref: Ref
    goals: list[DraftGoal] = Field(min_length=3, max_length=5)


class WeeklySummary(_Strict):
    """Use case 3: 3–4 sentences on the week: what went well, what slipped, one suggestion."""
    went_well: Sentence
    slipped: Sentence | None = None
    suggestion: Sentence
    value_refs: list[Ref] = Field(default_factory=list, max_length=5)


class ReportExplanation(_Strict):
    """Use case 4: why a value has its status, in plain language with the user's numbers."""
    value_ref: Ref
    status: Literal["none", "aligned", "needs_attention", "over_invested"]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=480)]
    facts: list[Sentence] = Field(max_length=4)


Clock = Annotated[str, StringConstraints(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")]


class RescheduleItem(_Strict):
    action_ref: Ref
    kind: Literal["time", "weekday"]
    text: Sentence
    to_time: Clock | None = None                  # kind "time": the suggested "HH:MM"
    to_weekday: int | None = Field(default=None, ge=0, le=6)    # kind "weekday": 0 = Monday (advice only)


class Reschedule(_Strict):
    """I-16.13: a better time of day (one tap) or weekday (advice) for up to 2 actions, from the user's check-ins."""
    items: list[RescheduleItem] = Field(max_length=2)


class RiskItem(_Strict):
    action_ref: Ref
    chance_pct: int = Field(ge=0, le=100)          # the chance of doing the next occurrence
    text: Sentence
    remedy: Literal["time", "pause", "smaller"]
    to_time: Clock | None = None                   # remedy "time": a better time from I-16.13


class SlipRisk(_Strict):
    """I-16.14: up to 2 actions likely to be missed this week, each with one remedy."""
    items: list[RiskItem] = Field(max_length=2)


class ReflectionItem(_Strict):
    action_ref: Ref
    theme: Literal["time", "energy", "forgot", "plans_changed", "motivation"]
    text: Sentence                                 # one question, never a judgement
    remedy: Literal["time", "goal", "reminder", "value"]
    to_time: Clock | None = None                   # remedy "time": a better time from I-16.13
    value_ref: Ref | None = None                   # remedy "value": the value the action serves


class ReflectionPrompt(_Strict):
    """I-16.15: one question about what keeps getting in the way of an action, with one remedy."""
    items: list[ReflectionItem] = Field(max_length=1)


class Resource(_Strict):
    name: Short
    contact: Short              # a phone number or a URL


class SafetyResponse(_Strict):
    """I-16.03: a sensitive topic → a gentle pointer to professional help; the feature stops there."""
    kind: Literal["resources"] = "resources"
    category: Literal["self_harm", "eating_disorder", "debt_crisis", "abuse", "medical", "legal", "financial"]
    message: Annotated[str, StringConstraints(min_length=1, max_length=600)]
    resources: list[Resource] = Field(max_length=4)


SCHEMAS = {
    "goal_sharpening": GoalSharpening,
    "custom_value_ideas": CustomValueIdeas,
    "weekly_summary": WeeklySummary,
    "report_explanation": ReportExplanation,
    "reschedule": Reschedule,
    "slip_risk": SlipRisk,
    "reflection_prompt": ReflectionPrompt,
}
USE_CASES = tuple(SCHEMAS)


class InvalidOutput(ValueError):
    """The provider's output doesn't match the schema; `errors` is a short, model-readable list for the retry."""

    def __init__(self, use_case, errors):
        super().__init__(f"{use_case}: invalid output: {errors}")
        self.errors = errors


def validate(use_case, raw):
    """The validated output as a plain dict; InvalidOutput otherwise."""
    if not isinstance(raw, dict):
        raise InvalidOutput(use_case, ["<root>: output must be a JSON object"])
    try:
        return SCHEMAS[use_case].model_validate(raw).model_dump(exclude_none=False)
    except ValidationError as exc:
        raise InvalidOutput(use_case, [f"{'.'.join(map(str, e['loc'])) or '<root>'}: {e['msg']}"
                                       for e in exc.errors()[:10]]) from None


def json_schema(use_case):
    """The JSON Schema of a use case's output (for model back-ends' prompts and the docs)."""
    return SCHEMAS[use_case].model_json_schema()
