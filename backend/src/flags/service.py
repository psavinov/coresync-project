"""Flag evaluation and cache (I-14.08).

* Sticky buckets: `sha256("<salt>:<user_id>")` → 0…9999. A user is in the rollout when bucket < rollout × 100, so
  raising the rollout only ever adds users, and the same user always gets the same answer. Variants use a second,
  independent hash (`"<salt>:variant:<user_id>"`) over the weights, so changing the rollout never moves a user
  between variants.
* Anonymous callers (no user) only see flags at 100 % with no targeting.
* Cache: all flags per process, keyed by `flag_settings.version` (one `_id` read per request, memoised in
  `flask.g`), TTL CACHE_TTL. Every admin change bumps the version, so a kill switch applies on the next request in
  every process; CACHE_TTL is only a safety net.
* Unknown keys evaluate to off / None: code can reference a flag before it's created.
"""
import hashlib
import logging

from flask import g, has_request_context

from rbac.service import _Cache

log = logging.getLogger(__name__)

CACHE_TTL = 30.0
BUCKETS = 10_000
CACHE = _Cache()


def bucket(salt, user_id, purpose=""):
    digest = hashlib.sha256(f"{salt}:{purpose}{user_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % BUCKETS


def bump_version(db):
    db.flag_settings.update_one({"_id": "global"}, {"$inc": {"version": 1}}, upsert=True)


def _db():
    from db.connection import get_db
    return get_db()


def load(db=None):
    """{key: flag doc} for the current version (cached)."""
    db = db if db is not None else _db()
    memo = g.get("_flags") if has_request_context() else None
    if memo is not None:
        return memo
    version = int((db.flag_settings.find_one({"_id": "global"}) or {}).get("version") or 0)
    flags = CACHE.get(version)
    if flags is None:
        flags = {doc["_id"]: doc for doc in db.flags.find()}
        CACHE.put(version, flags, CACHE_TTL)
    if has_request_context():
        g._flags = flags
    return flags


def _context(user, db):
    """(user_id, locale, roles, cohorts) for targeting; roles come from the entitlement service (cached)."""
    if not user:
        return None, None, set(), set()
    from rbac.service import entitlements
    try:
        roles = set(entitlements(user["_id"], db=db).roles)
    except Exception:                      # flags must never break a request
        log.warning("flags: entitlements unavailable for targeting", exc_info=True)
        roles = set()
    return user["_id"], user.get("language"), roles, set(user.get("cohorts") or [])


def _off(doc):
    return False if doc.get("type", "bool") == "bool" else doc.get("default_variant")


def _matches(targeting, locale, roles, cohorts):
    targeting = targeting or {}
    if targeting.get("locales") and locale not in targeting["locales"]:
        return False
    if targeting.get("roles") and not roles & set(targeting["roles"]):
        return False
    if targeting.get("cohorts") and not cohorts & set(targeting["cohorts"]):
        return False
    return True


def _pick_variant(doc, user_id):
    variants = [v for v in doc.get("variants") or [] if v.get("weight", 0) > 0]
    total = sum(v["weight"] for v in variants)
    point = bucket(doc.get("salt") or doc["_id"], user_id, "variant:") * total // BUCKETS
    for v in variants:
        if point < v["weight"]:
            return v["key"]
        point -= v["weight"]
    return doc.get("default_variant")


def evaluate_doc(doc, user_id, locale=None, roles=frozenset(), cohorts=frozenset()):
    """The flag's value for one user: True/False (bool) or a variant key."""
    if not doc.get("enabled"):
        return _off(doc)
    targeting = doc.get("targeting") or {}
    if user_id is None:
        has_rules = any(targeting.get(k) for k in ("locales", "roles", "cohorts"))
        return (True if doc.get("type", "bool") == "bool" else _pick_variant(doc, "anonymous")) \
            if doc.get("rollout", 0) >= 100 and not has_rules else _off(doc)
    if not _matches(targeting, locale, set(roles), set(cohorts)):
        return _off(doc)
    if bucket(doc.get("salt") or doc["_id"], user_id) >= doc.get("rollout", 0) * BUCKETS // 100:
        return _off(doc)
    return True if doc.get("type", "bool") == "bool" else _pick_variant(doc, user_id)


def assignment_doc(doc, user_id, locale=None, roles=frozenset(), cohorts=frozenset()):
    """Variant flags: the arm a signed-in user is in, or None when they are outside the audience (flag off, not
    targeted, outside the rollout). Unlike `evaluate_doc` it never answers with the default (I-14.10 exposures)."""
    if user_id is None or not doc.get("enabled") or doc.get("type") != "variant":
        return None
    if not _matches(doc.get("targeting"), locale, set(roles), set(cohorts)):
        return None
    if bucket(doc.get("salt") or doc["_id"], user_id) >= doc.get("rollout", 0) * BUCKETS // 100:
        return None
    variants = [v for v in doc.get("variants") or [] if v.get("weight", 0) > 0]
    return _pick_variant(doc, user_id) if variants else None


def assignment(key, user=None, db=None):
    db = db if db is not None else _db()
    doc = load(db).get(key)
    return None if doc is None else assignment_doc(doc, *_context(user, db))


def evaluate(key, user=None, db=None):
    db = db if db is not None else _db()
    doc = load(db).get(key)
    if doc is None:
        return None
    return evaluate_doc(doc, *_context(user, db))


def is_enabled(key, user=None, db=None):
    """Bool flags: True when on for this user. Unknown or variant flags: False."""
    return evaluate(key, user, db) is True


def variant(key, user=None, db=None):
    """Variant flags: the user's variant (or the default). Unknown flags: None."""
    value = evaluate(key, user, db)
    return value if isinstance(value, str) else None


def evaluate_all(user=None, db=None):
    """{key: value} for every flag (the frontend hook, I-14.09)."""
    db = db if db is not None else _db()
    ctx = _context(user, db)
    return {key: evaluate_doc(doc, *ctx) for key, doc in load(db).items()}
