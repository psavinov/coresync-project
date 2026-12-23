"""Consent records and API (plans/05 §5.4–5.5, plans/11 I-05.14).

`consents` is an **append-only** audit trail: every grant or withdrawal is a
new document `{_id, user_id, kind, version, granted, at, ip_hash, source}`;
nothing is ever updated or deleted except by account deletion. The current
state of a kind is its latest record.

Kinds:

| kind | meaning | can be withdrawn |
|------|---------|------------------|
| `terms`           | terms of service                                   | no (delete the account instead) |
| `privacy`         | privacy policy acknowledged                        | no |
| `marketing`       | product news emails (mirrors `users.subscribed_to_news`) | yes |
| `matching_values` | GDPR Art. 9: use my values/goals to find similar people | yes: also turns `discoverable` off and purges match candidates |
| `analytics`       | identified product analytics (plan 14, I-14.05)    | yes: also unlinks past events (actor removed, SF-037) |
| `ai_suggestions`  | AI drafts from my goals and progress (plan 16, I-16.05; in-house engine) | yes: also drops cached AI drafts |

The version recorded is always the server's current version for the kind
(`CONSENT_VERSIONS`, overridable with `CONSENT_VERSIONS='{"terms": "2027-01"}'`,
see I-13.10): a client can't claim to have accepted some other text.

    GET  /users/<id>/consents   -> {"current": {kind: {...}|null}, "versions": {...}, "history": [...]}
    POST /users/<id>/consents   {"kind": "marketing", "granted": false}
"""
import hashlib
import hmac
import json
import logging

from bson import ObjectId
from flask import Blueprint, current_app, has_request_context, request
from pydantic import BaseModel, ConfigDict

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.time_util import iso_utc, utcnow

log = logging.getLogger(__name__)

bp = Blueprint("consents", __name__)

COLLECTION = "consents"
KINDS = ("terms", "privacy", "marketing", "matching_values", "analytics", "ai_suggestions")
REQUIRED_KINDS = ("terms", "privacy")          # accepting is a condition of using the app
# terms/privacy: the published documents (frontend `src/legal/pages.js` LEGAL_VERSIONS, SF-039); bumping one asks every
# user to accept it again (ReConsent).
DEFAULT_VERSIONS = {"terms": "2026-12", "privacy": "2026-12-23", "marketing": "2026-11",
                    "matching_values": "2026-11", "analytics": "2026-11", "ai_suggestions": "2026-12"}
SOURCES = ("signup", "settings", "reconsent", "migration", "community_setup", "unsubscribe_link", "complaint")
HISTORY_LIMIT = 200

# kind -> callbacks(db, user_id) run after a withdrawal is recorded (plan 6 adds its purges here)
ON_WITHDRAW = {}


def on_withdraw(kind):
    def register(fn):
        ON_WITHDRAW.setdefault(kind, []).append(fn)
        return fn
    return register


def consent_versions(config=None):
    config = config if config is not None else current_app.config
    versions = dict(DEFAULT_VERSIONS)
    override = config.get("consent_versions")
    if isinstance(override, str) and override.strip():
        try:
            override = json.loads(override)
        except ValueError:
            log.error("CONSENT_VERSIONS is not valid JSON; using the defaults")
            override = {}
    if isinstance(override, dict):
        versions.update({k: str(v) for k, v in override.items() if k in KINDS and v})
    return versions


def ip_hash(ip, secret):
    if not ip:
        return None
    return hmac.new(secret.encode(), ip.encode(), hashlib.sha256).hexdigest()[:16]


def record_consent(user_id, kind, granted, *, source="settings", db=None, at=None):
    """Append one consent record (current version) and apply its side effects. Returns the record."""
    if kind not in KINDS:
        raise ValueError(f"unknown consent kind {kind!r}")
    db = db if db is not None else get_db()
    at = at or utcnow()
    doc = {
        "_id": ObjectId(),   # time-ordered: breaks ties between records in the same millisecond
        "user_id": user_id,
        "kind": kind,
        "version": consent_versions()[kind],
        "granted": bool(granted),
        "at": at,
        "ip_hash": ip_hash(request.remote_addr, current_app.config["secret_key"]) if has_request_context() else None,
        "source": source if source in SOURCES else "settings",
    }
    db[COLLECTION].insert_one(doc)
    _apply(db, user_id, kind, doc)
    return doc


def _apply(db, user_id, kind, doc):
    if kind in REQUIRED_KINDS and doc["granted"]:
        # Denormalised so every session response can flag outdated versions without a query (I-13.10).
        db.users.update_one({"_id": user_id}, {"$set": {f"accepted_versions.{kind}": doc["version"]}})
    if kind == "marketing":
        db.users.update_one({"_id": user_id}, {"$set": {"subscribed_to_news": doc["granted"]}})
    elif kind == "analytics":
        # Read by analytics.tracking on every event: identified analytics only with consent (I-14.05).
        db.users.update_one({"_id": user_id}, {"$set": {"analytics_consent": doc["granted"]}})
    elif kind == "ai_suggestions":
        # Read by ai.access on every AI call: off by default, drafts only after opting in (I-16.05).
        db.users.update_one({"_id": user_id}, {"$set": {"ai_opt_in": doc["granted"]}})
    elif kind == "matching_values":
        state = {"granted": doc["granted"], "at": doc["at"], "version": doc["version"]}
        update = {"social.consent_matching_values": state, "updated_at": doc["at"]}
        if not doc["granted"]:
            update["social.discoverable"] = False
        db.profiles.update_one({"_id": user_id}, {"$set": update})
    if not doc["granted"]:
        for hook in ON_WITHDRAW.get(kind, []):
            try:
                hook(db, user_id)
            except Exception:
                log.exception("Consent withdrawal hook %s failed for kind %s", hook.__name__, kind)


@on_withdraw("ai_suggestions")
def drop_ai_drafts(db, user_id):
    """Turning AI off also forgets the cached drafts (I-16.05) and the stored weekly AI recaps (I-16.09); accepted
    drafts are the user's own data and stay."""
    from ai import cache
    cache.drop_user(db, user_id)
    db.reports.update_many({"user_id": user_id, "ai_summary": {"$exists": True}}, {"$unset": {"ai_summary": ""}})


@on_withdraw("analytics")
def unlink_analytics_events(db, user_id):
    """Withdrawing analytics consent (SF-037) unlinks the events recorded under it: their pseudonymous actor (an HMAC
    of the user id per salt) is removed, so they stay only as anonymous counts. Already built daily aggregates
    (`metrics_daily`) hold no actors and are unchanged; new events carry no actor anyway (I-14.05)."""
    from analytics.tracking import EVENTS_COLLECTION, SALTS_COLLECTION, actor_for
    actors = [actor_for(user_id, salt["secret"]) for salt in db[SALTS_COLLECTION].find({}, {"secret": 1})]
    if actors:
        db[EVENTS_COLLECTION].update_many({"actor": {"$in": actors}}, {"$set": {"actor": None}})


@on_withdraw("matching_values")
def purge_match_candidates(db, user_id):
    """Withdrawing matching consent removes the user from every candidate list (plan 6 collection)."""
    db.match_candidates.delete_many({"$or": [{"user_id": user_id}, {"candidate_id": user_id}]})


def outdated_consents(user_doc, config=None):
    """Required kinds whose accepted version isn't the current one: the user must re-consent (I-13.10).
    Users from before versioned consents have no `accepted_versions` and are asked once."""
    accepted = (user_doc or {}).get("accepted_versions") or {}
    current = consent_versions(config)
    return [kind for kind in REQUIRED_KINDS if accepted.get(kind) != current[kind]]


def record_signup_consents(user_id, subscribed_to_news, db=None):
    """Sign-up accepts the current terms + privacy policy and records the marketing choice."""
    for kind in REQUIRED_KINDS:
        record_consent(user_id, kind, True, source="signup", db=db)
    record_consent(user_id, "marketing", bool(subscribed_to_news), source="signup", db=db)


def current_consents(user_id, db=None):
    """{kind: latest record or None} for every kind."""
    db = db if db is not None else get_db()
    current = {kind: None for kind in KINDS}
    for doc in db[COLLECTION].find({"user_id": user_id}).sort([("at", -1), ("_id", -1)]):
        if current.get(doc["kind"]) is None:
            current[doc["kind"]] = doc
    return current


def _public(doc):
    if doc is None:
        return None
    return {"kind": doc["kind"], "version": doc["version"], "granted": doc["granted"],
            "at": iso_utc(doc["at"]), "source": doc.get("source")}


class ConsentChange(BaseModel):
    model_config = ConfigDict(extra="ignore")
    kind: str
    granted: bool
    source: str = "settings"


@bp.route("/users/<user_id>/consents", methods=["GET"])
@returns_json
@token_required
def get_consents(user_id):
    db = get_db()
    history = db[COLLECTION].find({"user_id": user_id}).sort([("at", -1), ("_id", -1)]).limit(HISTORY_LIMIT)
    return json.dumps({
        "current": {k: _public(v) for k, v in current_consents(user_id, db).items()},
        "versions": consent_versions(),
        "history": [_public(d) for d in history],
    })


@bp.route("/users/<user_id>/consents", methods=["POST"])
@rate_limit(30, 60, "consents")
@returns_json
@token_required
def change_consent(user_id):
    change = ConsentChange.model_validate(json_body())
    if change.kind not in KINDS:
        return error(400, f"Unknown consent kind. Use one of: {', '.join(KINDS)}.")
    if change.kind in REQUIRED_KINDS and not change.granted:
        return error(400, "The terms and privacy policy can't be withdrawn; delete your account instead.", code="CONSENT_REQUIRED")
    doc = record_consent(user_id, change.kind, change.granted, source=change.source)
    return json.dumps(_public(doc)), 201

