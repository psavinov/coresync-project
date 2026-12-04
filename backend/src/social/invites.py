"""Send an invite (I-06.11, plans/06 §6.1 #3, §6.4): `POST /social/invites {candidate_ref, preset_id?, message?}`.

The sender picks a localized preset (`PRESETS`; texts live in the SPA, `common.community.invite_presets.<id>`)
and/or writes up to 200 characters. Checks, in order (the quota is only spent on an invite that is actually sent):

1. signed in, `social.enabled`, the sender is social-eligible and discoverable (403 with reasons / NOT_DISCOVERABLE);
2. `candidate_ref` is one of the sender's own card refs (else 404, like an unknown person);
3. `social.rules.can_invite` both ways. A pending invite between the pair → 409 INVITE_PENDING (both sides already
   see it in their boxes). Every other refusal (blocked, cooldown, invites closed, not eligible …) → 404, so the
   sender can't tell why;
4. the message passes the content filter (`kind="invite"`: slurs, profanity, links, emails, phones, handles →
   422 CONTENT_BLOCKED with `findings`) and the spam check (same text to 5 people in 24 h → 422 CONTENT_BLOCKED SPAM);
5. `social.invites_per_week` (free 1, advanced 10, premium 30) → 403 LIMIT_REACHED with `resets_at`.

Then the invite is stored (the partial unique index keeps one pending invite per pair: a race → 409), the pair
leaves both Discover lists, and the recipient gets an `invite.received` inbox notice that names nobody.
Aliases are frozen on the invite: `alias_from` is how the recipient sees the sender, `alias_to` how the sender saw
the recipient, so both boxes keep showing the names each side knew.
"""
import json
import uuid
from typing import Annotated, Optional

from flask import Blueprint, g
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from pymongo.errors import DuplicateKeyError

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from notifications.service import notify
from rbac.decorators import Denied, check_limit, requires_feature
from social import INVITES, MATCH_CANDIDATES, refs
from social.aliases import alias_key
from social.content_filter import check_text, record_sent, spam_check
from social.discover import _gate
from social.matching import purge_pair
from social.models import INVITE_MESSAGE_MAX, Invite
from social.rules import can_invite
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.time_util import iso_utc, utcnow

bp = Blueprint("social_invites", __name__)
PRESETS = ("accountability", "health_goals", "career_goals", "share_values", "mentor", "say_hello")


class InviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    candidate_ref: Annotated[str, StringConstraints(min_length=1, max_length=refs.MAX_REF_LENGTH)]
    preset_id: Optional[str] = None
    message: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=INVITE_MESSAGE_MAX)]] = None

    @model_validator(mode="after")
    def _something(self):
        if self.preset_id is not None and self.preset_id not in PRESETS:
            raise ValueError("unknown preset")
        if not self.message:
            self.message = None
        if self.message is None and self.preset_id is None:
            raise ValueError("pick a preset or write a message")
        return self


def _alias(db, viewer, other):
    row = db[MATCH_CANDIDATES].find_one({"user_id": viewer, "candidate_id": other}, {"alias": 1}) or {}
    return row.get("alias") or alias_key(viewer, other)


def send_invite(db, sender, recipient, preset_id=None, message=None, now=None):
    """Stores the invite and does the side effects; returns the document or None when a pending one won the race."""
    now = now or utcnow()
    doc = Invite(_id=uuid.uuid4().hex, from_user=sender, to_user=recipient, preset_id=preset_id, message=message,
                 alias_from=_alias(db, recipient, sender), alias_to=_alias(db, sender, recipient),
                 created_at=now).to_bson()
    try:
        db[INVITES].insert_one(doc)
    except DuplicateKeyError:
        return None
    if message:
        record_sent(db, sender, message, recipient, now)
    purge_pair(db, sender, recipient)
    notify(recipient, "invite.received", "INVITE_RECEIVED", {}, data={"invite_id": doc["_id"]}, db=db)
    return doc


@bp.route("/social/invites", methods=["POST"])
@rate_limit(30, 3600, "social_invite")
@returns_json
@token_required
@requires_feature("social.enabled")
def create_invite():
    body = InviteIn(**json_body())
    db, me = get_db(), g.current_user["_id"]
    denied = _gate(db, me)
    if denied:
        return denied
    target = refs.verify(body.candidate_ref, me, kind="candidate")
    if target is None or target == me:
        return error(404, "Person not found.", code="NOT_FOUND")
    decision = can_invite(db, me, target)
    if decision.reason == "INVITE_PENDING":
        return error(409, "There is already a pending invite between you.", code="INVITE_PENDING")
    if not decision:
        return error(404, "Person not found.", code="NOT_FOUND")
    if body.message:
        verdict = check_text(body.message, kind="invite")
        if not verdict.blocked:
            verdict = spam_check(db, me, body.message, target)
        if verdict.blocked:
            return error(422, "This message can't be sent.", code="CONTENT_BLOCKED", findings=list(verdict.reasons),
                         fields=[{"field": "message", "rule": "content"}])
    try:
        check_limit("social.invites_per_week")
    except Denied as exc:
        return exc.response
    doc = send_invite(db, me, target, body.preset_id, body.message)
    if doc is None:
        return error(409, "There is already a pending invite between you.", code="INVITE_PENDING")
    return json.dumps({"id": doc["_id"], "status": doc["status"], "expires_at": iso_utc(doc["expires_at"])}), 201
