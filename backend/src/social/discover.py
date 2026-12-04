"""Discover API (I-06.09, plans/06 §6.4): anonymous, explained suggestions from `match_candidates`.

    GET  /social/matches?cursor=           a page of PAGE_SIZE cards, best first; `next_cursor` or null
    POST /social/matches/<card_id>/dismiss "Not interested": a 30-day cooldown, the card leaves both lists

Who may call: signed in, `social.enabled`, social-eligible and discoverable (403 with the eligibility reasons, or
NOT_DISCOVERABLE). Pages per day are limited by role (`social.match_pages_per_day`: free 3, advanced 5, premium 10;
403 LIMIT_REACHED), which bounds browsing and scraping; every page request counts.

Privacy: a card is `db.serializers.anonymous_card` (each field behind the candidate's visibility flags, city
generalised by k-anonymity) with `card_id` = an opaque per-viewer ref (`social.refs`, kind "candidate"). The alias
is the per-viewer one stored with the row, rendered in the viewer's language. "Why you match" lists shared values
and goal areas only when the candidate shows those. No user id, handle or name is ever in a response. Rows are
re-checked against `social.rules` on read (one bulk load), so a pair that changed since the last job run is
hidden at once and purged. The cursor is opaque too (score + alias key, base64).
"""
import base64
import datetime as dt
import json

from flask import Blueprint, g, request

from db.connection import get_db
from db.serializers import anonymous_card
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.decorators import requires_feature, uses_quota
from social import COOLDOWNS, MATCH_CANDIDATES, refs
from social.aliases import discoverable_city_counts, render_alias
from social.eligibility import social_eligibility
from social.matching import purge_pair
from social.models import Cooldown
from social.rules import load_pairs, load_users, see_decision
from social.scoring import badge, params
from suggestions.repository import resolve_lang
from util.http import error
from util.time_util import utcnow

bp = Blueprint("social_discover", __name__)
PAGE_SIZE = 10
DISMISS_DAYS = 30
PROFILE_FIELDS = {"intents": 1, "languages": 1, "derived": 1, "bio": 1, "life_stage": 1, "country": 1, "city_id": 1,
                  "social": 1, "created_at": 1}


def _encode(row):
    return base64.urlsafe_b64encode(f"{row['score']:.6f}|{row.get('alias') or ''}".encode()).decode().rstrip("=")


def _decode(cursor):
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        score, alias = raw.split("|", 1)
        return float(score), alias
    except (ValueError, UnicodeDecodeError):
        return None


def _gate(db, me):
    verdict = social_eligibility(db, me)
    if not verdict.eligible:
        first = verdict.reasons[0]
        return error(403, first["message"], code=first["code"], params=first["params"], reasons=verdict.reasons)
    profile = db.profiles.find_one({"_id": me}, {"social.discoverable": 1}) or {}
    if not (profile.get("social") or {}).get("discoverable"):
        return error(403, "Turn on “Let people find me” to see suggestions.", code="NOT_DISCOVERABLE")
    return None


def _titles(db, keys, lang):
    titles = {}
    for doc in db.value_templates.find({"_id": {"$in": list(keys)}}, {"i18n": 1}):
        i18n = doc.get("i18n") or {}
        titles[doc["_id"]] = (i18n.get(lang) or {}).get("title") or (i18n.get("en") or {}).get("title") or doc["_id"]
    return titles


def _why(row, card, thresholds):
    shared = row.get("shared") or {}
    parts = []
    if "top_values" in card and shared.get("values"):
        parts.append({"kind": "values", "keys": shared["values"][:3]})
    if "focus_areas" in card and shared.get("goal_categories"):
        parts.append({"kind": "goal_categories", "keys": shared["goal_categories"][:2]})
    if shared.get("intents"):
        parts.append({"kind": "intents", "keys": shared["intents"][:2]})
    return {"badge": badge(row["score"], thresholds), "parts": parts}


@bp.route("/social/matches", methods=["GET"])
@returns_json
@token_required
@requires_feature("social.enabled")
def list_matches():
    db, me = get_db(), g.current_user["_id"]
    denied = _gate(db, me)
    if denied:
        return denied
    query = {"user_id": me}
    if request.args.get("cursor"):
        position = _decode(request.args["cursor"][:200])
        if position is None:
            return error(400, "Invalid cursor.", code="VALIDATION_ERROR", fields=[{"field": "cursor", "rule": "format"}])
        score, alias = position
        query["$or"] = [{"score": {"$lt": score}}, {"score": score, "alias": {"$gt": alias}}]
    return _page(db, me, query)


@uses_quota("social.match_pages_per_day")
def _page(db, me, query):
    now = utcnow()
    rows = list(db[MATCH_CANDIDATES].find(query).sort([("score", -1), ("alias", 1)]).limit(PAGE_SIZE * 2 + 1))
    ids = [r["candidate_id"] for r in rows]
    facts, pairs = load_users(db, [me] + ids, now), load_pairs(db, me, ids, now)
    visible = []
    for row in rows:
        if see_decision(facts[me], facts[row["candidate_id"]], pairs[row["candidate_id"]]):
            visible.append(row)
        else:
            purge_pair(db, me, row["candidate_id"])                       # stale since the last run
    more = len(visible) > PAGE_SIZE or len(rows) == PAGE_SIZE * 2 + 1
    page = visible[:PAGE_SIZE]
    profiles = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": [r["candidate_id"] for r in page]}},
                                                     PROFILE_FIELDS)}
    counts = discoverable_city_counts(db, [p.get("city_id") for p in profiles.values()])
    lang = resolve_lang((g.current_user or {}).get("language"))
    thresholds = params()[1]["badges"]
    cards, keys = [], set()
    for row in page:
        profile = profiles.get(row["candidate_id"])
        if profile is None:
            continue
        card = anonymous_card(profile, refs.make_ref(me, row["candidate_id"], kind="candidate"), city_counts=counts)
        card["alias"] = render_alias(row.get("alias"), lang)
        card["why"] = _why(row, card, thresholds)
        keys.update(card.get("top_values") or [])
        keys.update(row.get("shared", {}).get("values") or [])
        cards.append(card)
    labels = {"values": _titles(db, keys, lang)}
    return json.dumps({"items": cards, "labels": labels,
                       "next_cursor": _encode(page[-1]) if more and page else None})


@bp.route("/social/matches/<card_id>/dismiss", methods=["POST"])
@returns_json
@token_required
@requires_feature("social.enabled")
def dismiss(card_id):
    db, me = get_db(), g.current_user["_id"]
    target = refs.verify(card_id[:refs.MAX_REF_LENGTH], me, kind="candidate")
    if target is None:
        return error(404, "Suggestion not found.", code="NOT_FOUND")
    now = utcnow()
    cooldown = Cooldown(users=[me, target], cause="dismissed", created_at=now,
                        until=now + dt.timedelta(days=DISMISS_DAYS)).to_bson()
    existing = db[COOLDOWNS].find_one({"pair_key": cooldown["pair_key"]}, {"until": 1})
    if existing is None or existing["until"] < cooldown["until"]:          # never shortens a longer cooldown
        db[COOLDOWNS].update_one({"pair_key": cooldown["pair_key"]}, {"$set": cooldown}, upsert=True)
    purge_pair(db, me, target)
    return "", 204
