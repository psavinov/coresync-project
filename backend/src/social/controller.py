"""Social API (plans/06 §6.4). So far: `POST /social/reports` (I-06.18); `POST/GET/DELETE /social/blocks` (I-06.15).

Reporting is never gated by plan or feature flag (safety first); it needs a signed-in user and an opaque reference
to the person (`target_ref`: a card's `candidate` ref or a `user` ref, I-06.02). Unknown, expired or someone else's
refs answer 404, like an unknown person.
"""
import json

from flask import Blueprint, current_app, g
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated, Literal, Optional

from db.connection import get_db
from metrics import count
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from social import refs
from social.models import REPORT_CONTEXTS, REPORT_REASONS
from social.aliases import alias_key, render_alias
from social.blocking import block, blocks_of, unblock, was_contact
from social.reports import file_report
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.idempotency import idempotent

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
@idempotent                                  # I-15.05
def create_report():
    body = ReportIn(**json_body())
    me = g.current_user["_id"]
    target = resolve_person(body.target_ref, me)
    if target is None or get_db().users.count_documents({"_id": target}, limit=1) == 0:
        return error(404, "Person not found.", code="NOT_FOUND")
    report, created, _ = file_report(get_db(), me, target, body.context, body.reason, body.note, body.ref_id,
                                     config=current_app.config)
    if created:
        count("social_actions_total", action="report_filed")            # OB-11
    return json.dumps({"id": report["_id"], "status": report["status"]}), (201 if created else 200)


# --- blocks (I-06.15) ----------------------------------------------------------------------------------------------

class BlockIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_ref: Annotated[str, StringConstraints(min_length=1, max_length=refs.MAX_REF_LENGTH)]


def _language():
    lang = str((g.current_user or {}).get("language") or "en").split("-")[0]
    return lang if lang in ("en", "ru", "es") else "en"


def _block_item(db, row, lang):
    """No raw id of the blocked person: a handle only if they were once a contact (already revealed), else the
    alias the blocker would have seen."""
    me, other = row["blocker"], row["blocked"]
    label = None
    if was_contact(db, me, other):
        profile = db.profiles.find_one({"_id": other}, {"handle": 1}) or {}
        label = profile.get("handle")
    return {"id": row["_id"], "created_at": row["created_at"].isoformat(timespec="seconds"),
            "label": label or render_alias(alias_key(me, other), lang), "was_contact": label is not None}


@bp.route("/social/blocks", methods=["POST"])
@rate_limit(60, 3600, "social_block")
@returns_json
@token_required
def create_block():
    body = BlockIn(**json_body())
    me, db = g.current_user["_id"], get_db()
    target = resolve_person(body.user_ref, me)
    if target is None or target == me or db.users.count_documents({"_id": target}, limit=1) == 0:
        return error(404, "Person not found.", code="NOT_FOUND")
    row, created = block(db, me, target)
    if created:
        count("social_actions_total", action="user_blocked")            # OB-11
    return json.dumps(_block_item(db, row, _language())), (201 if created else 200)


@bp.route("/social/blocks", methods=["GET"])
@returns_json
@token_required
def list_blocks():
    db, lang = get_db(), _language()
    return json.dumps({"items": [_block_item(db, row, lang) for row in blocks_of(db, g.current_user["_id"])]})


@bp.route("/social/blocks/<block_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_block(block_id):
    if not unblock(get_db(), g.current_user["_id"], block_id[:64]):
        return error(404, "Block not found.", code="NOT_FOUND")
    return "", 204
