"""Social API (plans/06 §6.4). So far: `POST /social/reports` (I-06.18).

Reporting is never gated by plan or feature flag (safety first); it needs a signed-in user and an opaque reference
to the person (`target_ref`: a card's `candidate` ref or a `user` ref, I-06.02). Unknown, expired or someone else's
refs answer 404, like an unknown person.
"""
import json

from flask import Blueprint, current_app, g
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated, Literal, Optional

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from social import refs
from social.models import REPORT_CONTEXTS, REPORT_REASONS
from social.reports import file_report
from util.http import error, json_body
from util.rate_limit import rate_limit

bp = Blueprint("social", __name__)


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_ref: Annotated[str, StringConstraints(min_length=1, max_length=refs.MAX_REF_LENGTH)]
    context: Literal[REPORT_CONTEXTS]
    reason: Literal[REPORT_REASONS]
    note: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]] = None
    ref_id: Optional[Annotated[str, StringConstraints(max_length=100)]] = Field(default=None)


def resolve_person(ref, viewer_id):
    for kind in refs.KINDS:
        target = refs.verify(ref, viewer_id, kind=kind)
        if target:
            return target
    return None


@bp.route("/social/reports", methods=["POST"])
@rate_limit(20, 3600, "social_report")
@returns_json
@token_required
def create_report():
    body = ReportIn(**json_body())
    me = g.current_user["_id"]
    target = resolve_person(body.target_ref, me)
    if target is None or get_db().users.count_documents({"_id": target}, limit=1) == 0:
        return error(404, "Person not found.", code="NOT_FOUND")
    report, created, _ = file_report(get_db(), me, target, body.context, body.reason, body.note, body.ref_id,
                                     config=current_app.config)
    return json.dumps({"id": report["_id"], "status": report["status"]}), (201 if created else 200)
