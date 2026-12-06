"""AI draft endpoints (plans/16). Every handler goes through `ai.access.run` (kill switch, opt-in, quota) and returns
the service's result as is: `{use_case, kind: "draft" | "resources", label: "ai_suggestion", output, …}`.

    POST /api/v1/users/<id>/ai/report-explanation   {"value_id": "...", "lang"?: "en|ru|es"}     (I-16.08)
    GET  /api/v1/users/<id>/ai/weekly-summary        → {"summary": {...} | null}                   (I-16.09)
    POST /api/v1/users/<id>/ai/goal-sharpening       {"title", "value_id", "lang"?}               (I-16.06)

Errors: 503 `AI_DISABLED` (kill switch), 403 `AI_OPT_IN_REQUIRED`, 403 `LIMIT_REACHED` (`ai.requests_per_day`),
503 `AI_UNAVAILABLE` (no valid answer: show the report as it is), 404 for an unknown value.
"""
import json
from typing import Literal, Optional

from flask import Blueprint, g
from pydantic import BaseModel, ConfigDict, Field

from ai import access, service, templates
from api_docs.openapi import api_doc
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.archive import ACTIVE
from util.http import error, json_body, not_found
from util.rate_limit import rate_limit

bp = Blueprint("ai", __name__)

ERRORS = {403: {"AI_OPT_IN_REQUIRED", "LIMIT_REACHED"}, 503: {"AI_DISABLED", "AI_UNAVAILABLE"}}


def unavailable():
    return error(503, "No AI suggestion is available right now.", code="AI_UNAVAILABLE")


class SharpenRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(min_length=1, max_length=200)
    value_id: str = Field(min_length=1, max_length=64, pattern=r"^[^$]")
    lang: Optional[Literal["en", "ru", "es"]] = None


FALLBACK_IDEAS = 5


class ExplainRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    value_id: str = Field(min_length=1, max_length=64, pattern=r"^[^$]")
    lang: Optional[Literal["en", "ru", "es"]] = None


def language(lang):
    """The requested language, else the user's (en/ru/es)."""
    return templates.resolve_lang(lang or g.current_user.get("language"))


def respond(use_case, request, lang, **kwargs):
    """Run one use case for the signed-in user and turn every outcome into a response."""
    try:
        result = access.run(get_db(), g.current_user, use_case, request, language=lang, **kwargs)
    except access.Blocked as exc:
        return exc.response
    except service.AIUnavailable:
        return unavailable()
    return json.dumps(result, ensure_ascii=False, default=str)


@bp.route("/users/<user_id>/ai/report-explanation", methods=["POST"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@api_doc(errors=ERRORS)
def explain_report_value(user_id):
    """Why a value has its report status, in plain language with the user's own numbers (I-16.08). A draft labelled
    `ai_suggestion`; the report itself doesn't change."""
    body = ExplainRequest.model_validate(json_body())
    if get_db().values.find_one({"_id": body.value_id, "user_id": user_id, **ACTIVE}, {"_id": 1}) is None:
        return not_found("Value")
    return respond("report_explanation", {"value_id": body.value_id}, language(body.lang))


@bp.route("/users/<user_id>/ai/weekly-summary", methods=["GET"])
@returns_json
@token_required
def weekly_summary(user_id):
    """The latest weekly AI recap (I-16.09), made by a background job after the weekly report snapshot:
    `{"summary": {report_id, week, created_at, kind, label, output: {went_well, slipped, suggestion, value_ids}} |
    null}`. Null when there is none from the last 8 days or AI suggestions are off."""
    from ai import weekly
    summary = weekly.latest(get_db(), user_id) if access.opted_in(g.current_user) else None
    return json.dumps({"summary": summary}, ensure_ascii=False, default=str)


@bp.route("/users/<user_id>/ai/goal-sharpening", methods=["POST"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@api_doc(errors={403: ERRORS[403], 503: {"AI_DISABLED"}})
def sharpen_goal(user_id):
    """Turn a vague goal title into a measurable draft: minimum / target / stretch levels and up to 3 starter actions
    (I-16.06). Synchronous with a 10 s limit. Nothing is saved: the editor shows the draft to accept, edit or dismiss.
    When no AI answer comes in time: `{kind: "fallback", items: [catalogue goal ideas]}` instead of an error."""
    from ai import catalogue
    from suggestions import personal
    body = SharpenRequest.model_validate(json_body())
    db = get_db()
    value = db.values.find_one({"_id": body.value_id, "user_id": user_id, **ACTIVE})
    if value is None:
        return not_found("Value")
    lang = language(body.lang)
    material = catalogue.for_goal_sharpening(db, user_id, body.value_id, lang)
    try:
        result = access.run(db, g.current_user, "goal_sharpening", {"title": body.title, "value_id": body.value_id},
                            language=lang, catalogue=material)
    except access.Blocked as exc:
        return exc.response
    except service.AIUnavailable:
        ideas = personal.goal_suggestions(db, user_id, value, lang, FALLBACK_IDEAS)["items"]
        result = {"use_case": "goal_sharpening", "kind": "fallback", "language": lang, "items": ideas}
    return json.dumps(result, ensure_ascii=False, default=str)
