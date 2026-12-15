"""Invites (plans/06 §6.1 #3–6, §6.4). Sending (I-06.11): `POST /social/invites {candidate_ref, preset_id?, message?}`;
boxes, accept, decline and withdraw (I-06.12) are further down.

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
import datetime as dt
import json
import logging
import uuid
from typing import Annotated, Optional

from flask import Blueprint, g, request
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from pymongo.errors import DuplicateKeyError

from db.connection import get_db
from metrics import count
from db.serializers import anonymous_card, contact_view
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from notifications.service import notify
from rbac.decorators import Denied, check_limit, requires_feature
from social import CONTACTS, CONVERSATIONS, INVITES, MATCH_CANDIDATES, discover, pair_key, refs
from social.aliases import alias_key, discoverable_city_counts, render_alias
from social.content_filter import check_text, record_sent, spam_check
from social.discover import _gate
from social.eligibility import social_eligibility
from social.matching import purge_pair, recompute_for
from social.cooldowns import start_cooldown
from social.models import INVITE_MESSAGE_MAX, Contact, Conversation, Invite
from social.rules import can_invite
from suggestions.repository import resolve_lang
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.time_util import iso_utc, utcnow
from util.idempotency import idempotent
from social.rollout import social_rollout

log = logging.getLogger(__name__)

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
    count("domain_events_total", event="invite_sent")                  # OB-11
    count("social_actions_total", action="invite_sent")
    return doc


@bp.route("/social/invites", methods=["POST"])
@rate_limit(30, 3600, "social_invite")
@returns_json
@token_required
@social_rollout
@requires_feature("social.enabled")
@idempotent                                  # I-15.05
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
            count("social_actions_total", action="content_filtered")   # OB-11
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


# --- boxes and responses (I-06.12) -------------------------------------------------------------------------------------
#
#   GET  /social/invites?box=received|sent
#   POST /social/invites/<id>/accept     the recipient: contact + conversation, both profiles revealed
#   POST /social/invites/<id>/decline    the recipient: silent; a 90-day cooldown for the pair
#   POST /social/invites/<id>/withdraw   the sender: the pair is free again (no cooldown)
#
# Reveal rule: before acceptance the recipient sees the sender's anonymous card (`anonymous_card`, alias_from) with a
# `user` ref for Block / Report, and the sender sees only the alias they invited (alias_to). Names, handles and
# avatars (`contact_view`) appear only in the accept response and for accepted invites in the sent box.
# Declining is silent: the sender's box shows "no_response" for pending, declined and blocked invites alike, and
# "expired" once `expires_at` passes; withdrawn invites leave the box. Someone else's invite id answers 404.

BOX_LIMIT = 50
SENT_DAYS = 30


def _invite_out(doc):
    out = {"id": doc["_id"], "preset_id": doc.get("preset_id"), "message": doc.get("message"),
           "created_at": iso_utc(doc["created_at"]), "expires_at": iso_utc(doc["expires_at"])}
    return {key: value for key, value in out.items() if value is not None}


def _sent_status(doc, now):
    if doc["status"] in ("accepted", "expired"):
        return doc["status"]
    return "expired" if doc["expires_at"] <= now else "no_response"


def _contact_of(db, pair):
    return db[CONTACTS].find_one({"pair_key": pair, "active": True}, {"_id": 1})


@bp.route("/social/invites", methods=["GET"])
@returns_json
@token_required
@social_rollout
@requires_feature("social.enabled")
def list_invites():
    db, me, now = get_db(), g.current_user["_id"], utcnow()
    box = request.args.get("box", "received")
    if box not in ("received", "sent"):
        return error(400, "Unknown box.", code="VALIDATION_ERROR", fields=[{"field": "box", "rule": "enum"}])
    lang = resolve_lang((g.current_user or {}).get("language"))
    items = []
    if box == "received":
        docs = list(db[INVITES].find({"to_user": me, "status": "pending", "expires_at": {"$gt": now}})
                    .sort("created_at", -1).limit(BOX_LIMIT))
        profiles = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": [d["from_user"] for d in docs]}},
                                                         discover.PROFILE_FIELDS)}
        counts = discoverable_city_counts(db, [p.get("city_id") for p in profiles.values()])
        for doc in docs:
            profile = profiles.get(doc["from_user"])
            if profile is None:
                continue
            card = anonymous_card(profile, refs.make_ref(me, doc["from_user"], kind="user"), city_counts=counts)
            card["alias"] = render_alias(doc.get("alias_from"), lang)
            items.append({**_invite_out(doc), "from": card})
    else:
        docs = list(db[INVITES].find({"from_user": me, "status": {"$ne": "withdrawn"}, "withdrawn_at": None,
                                      "created_at": {"$gte": now - dt.timedelta(days=SENT_DAYS)}})
                    .sort("created_at", -1).limit(BOX_LIMIT))
        accepted = [d["to_user"] for d in docs if d["status"] == "accepted"]
        revealed = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": accepted}})} if accepted else {}
        for doc in docs:
            item = {**_invite_out(doc), "status": _sent_status(doc, now),
                    "to": {"alias": render_alias(doc.get("alias_to"), lang)}}
            if item["status"] == "accepted" and doc["to_user"] in revealed:
                item["to"]["person"] = contact_view(revealed[doc["to_user"]])
            items.append(item)
    return json.dumps({"items": items})


def _pending_for(db, invite_id, field, me, now):
    return db[INVITES].find_one({"_id": invite_id[:64], field: me, "status": "pending", "expires_at": {"$gt": now}})


@bp.route("/social/invites/<invite_id>/accept", methods=["POST"])
@rate_limit(60, 3600, "social_invite_respond")
@returns_json
@token_required
@social_rollout
@requires_feature("social.enabled")
def accept_invite(invite_id):
    db, me, now = get_db(), g.current_user["_id"], utcnow()
    doc = _pending_for(db, invite_id, "to_user", me, now)
    if doc is None:
        return error(404, "Invite not found.", code="NOT_FOUND")
    verdict = social_eligibility(db, me)
    if not verdict.eligible:
        first = verdict.reasons[0]
        return error(403, first["message"], code=first["code"], params=first["params"], reasons=verdict.reasons)
    try:
        check_limit("social.max_contacts", usage=lambda uid: db[CONTACTS].count_documents({"users": uid, "active": True}))
    except Denied as exc:
        return exc.response
    contact = accept(db, doc, now)
    if contact is None:
        return error(404, "Invite not found.", code="NOT_FOUND")
    other = db.profiles.find_one({"_id": doc["from_user"]}) or {"_id": doc["from_user"]}
    return json.dumps({"id": doc["_id"], "status": "accepted", "contact_id": contact["_id"],
                       "conversation_id": contact["conversation_id"], "person": contact_view(other)})


def accept(db, doc, now=None):
    """pending → accepted (atomically, so two clicks make one contact), then the contact, its conversation, the pair
    purged from matching, and an `invite.accepted` notice for the sender. None when the invite was no longer pending."""
    now = now or utcnow()
    won = db[INVITES].find_one_and_update({"_id": doc["_id"], "status": "pending"},
                                          {"$set": {"status": "accepted", "responded_at": now}})
    if won is None:
        return None
    pair = pair_key(doc["from_user"], doc["to_user"])
    contact = Contact(_id=uuid.uuid4().hex, users=[doc["from_user"], doc["to_user"]], invite_id=doc["_id"],
                      created_at=now).to_bson()
    try:
        db[CONTACTS].insert_one(contact)
    except DuplicateKeyError:                                          # already contacts: reuse that one
        contact = _contact_of(db, pair)
    conversation = Conversation(_id=uuid.uuid4().hex, contact_id=contact["_id"],
                                participants=[doc["from_user"], doc["to_user"]], created_at=now).to_bson()
    db[CONVERSATIONS].update_one({"contact_id": contact["_id"]}, {"$setOnInsert": conversation}, upsert=True)
    conversation_id = db[CONVERSATIONS].find_one({"contact_id": contact["_id"]}, {"_id": 1})["_id"]
    purge_pair(db, doc["from_user"], doc["to_user"])
    notify(doc["from_user"], "invite.accepted", "INVITE_ACCEPTED", {},
           data={"invite_id": doc["_id"], "contact_id": contact["_id"]}, db=db)
    count("domain_events_total", event="invite_accepted")              # OB-11
    count("social_actions_total", action="invite_accepted")
    return {"_id": contact["_id"], "conversation_id": conversation_id}


@bp.route("/social/invites/<invite_id>/decline", methods=["POST"])
@rate_limit(60, 3600, "social_invite_respond")
@returns_json
@token_required
@social_rollout
@requires_feature("social.enabled")
def decline_invite(invite_id):
    db, me, now = get_db(), g.current_user["_id"], utcnow()
    doc = _pending_for(db, invite_id, "to_user", me, now)
    if doc is None or db[INVITES].update_one({"_id": doc["_id"], "status": "pending"},
                                             {"$set": {"status": "declined", "responded_at": now}}).modified_count == 0:
        return error(404, "Invite not found.", code="NOT_FOUND")
    start_cooldown(db, doc["from_user"], me, "declined", now)
    count("social_actions_total", action="invite_declined")             # OB-11
    return "", 204


@bp.route("/social/invites/<invite_id>/withdraw", methods=["POST"])
@rate_limit(60, 3600, "social_invite_respond")
@returns_json
@token_required
@social_rollout
@requires_feature("social.enabled")
def withdraw_invite(invite_id):
    db, me, now = get_db(), g.current_user["_id"], utcnow()
    doc = db[INVITES].find_one({"_id": invite_id[:64], "from_user": me, "status": {"$in": ["pending", "declined",
                                                                                          "blocked"]}})
    if doc is None or doc["expires_at"] <= now:
        return error(404, "Invite not found.", code="NOT_FOUND")
    # Declined and blocked invites look pending to the sender, so withdrawing them must look the same: the stored
    # status only changes for a really pending invite (a decline's cooldown stays).
    withdrawn = db[INVITES].update_one({"_id": doc["_id"], "status": "pending"},
                                       {"$set": {"status": "withdrawn", "responded_at": now}}).modified_count
    db[INVITES].update_one({"_id": doc["_id"], "status": {"$in": ["declined", "blocked"]}},
                           {"$set": {"withdrawn_at": now}})
    if withdrawn:
        # B-049: sending purged the pair from both lists (purge_pair); a withdrawn invite frees the pair, so rebuild
        # the sender's list now (it also re-adds the sender to the recipient's list) instead of waiting for the night.
        try:
            recompute_for(db, me, now=now)
        except Exception:                    # the withdraw itself succeeded; the nightly run catches up
            log.exception("match list recompute after a withdrawn invite failed")
    return "", 204
