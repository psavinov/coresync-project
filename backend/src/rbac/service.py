"""Effective entitlements (I-07.05, plans/07 §7.5): "what may this user do?".

`entitlements(user_id)` merges the user's roles into one value per registry feature:

* roles = the user's active assignments (not revoked, not expired) **plus** `rbac_settings.default_role`, which
  every user holds implicitly (a staff-only assignment still gets the free tier's product features);
* bool features: OR; limit features: max, and `None` (unlimited) wins; a feature no role defines gets the
  registry default (least privilege). Unknown roles (deleted, typo) are ignored.

Caching: per request in `flask.g`, and in-process for up to CACHE_TTL seconds keyed by
(user_id, rbac_settings.version, users.rbac_version). Admin role or settings edits bump the global version and
grants/revokes bump the user's version (`bump_user_version`), so a change applies on the next request; an entry
also ends when the earliest of its assignments expires. Only the settings version is read per request (one `_id`
lookup); the user's version comes from the user document `token_required` already loaded.
"""
import dataclasses
import threading
import time

from flask import g, has_app_context, has_request_context

from rbac.features import FEATURES, spec
from util.time_util import utcnow

CACHE_TTL = 60.0
DEFAULT_ROLE = "free"
_MISSING = object()


@dataclasses.dataclass(frozen=True)
class Entitlements:
    user_id: str
    roles: tuple                    # effective role ids, assigned ones first, the default role last
    features: dict                  # key -> bool (bool features) or int | None (limits; None = unlimited)
    assigned: tuple = ()            # roles from active assignments (no default)

    def enabled(self, key):
        if spec(key)["type"] != "bool":
            raise TypeError(f"{key} is a limit; use limit()")
        return self.features[key]

    def limit(self, key):
        if spec(key)["type"] != "limit":
            raise TypeError(f"{key} is a bool; use enabled()")
        return self.features[key]

    def as_dict(self):
        return {"features": dict(self.features), "roles": list(self.roles)}


class _Cache:
    """Tiny thread-safe TTL cache (per process)."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._items = {}
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            value, expires = item
            if self.clock() >= expires:
                del self._items[key]
                return None
            return value

    def put(self, key, value, ttl):
        with self._lock:
            if len(self._items) > 10_000:       # stale keys (old versions) pile up only slowly; drop them all
                self._items.clear()
            self._items[key] = (value, self.clock() + max(0.0, ttl))

    def clear(self):
        with self._lock:
            self._items.clear()


CACHE = _Cache()


# --- versions ------------------------------------------------------------------------------------------------------

def settings(db):
    doc = db.rbac_settings.find_one({"_id": "global"}) or {}
    return {"default_role": doc.get("default_role") or DEFAULT_ROLE, "version": int(doc.get("version") or 0)}


def bump_global_version(db):
    """Invalidate every cached entitlement (role edits, default role change)."""
    db.rbac_settings.update_one({"_id": "global"}, {"$inc": {"version": 1}, "$setOnInsert": {"default_role": DEFAULT_ROLE}},
                                upsert=True)


def bump_user_version(db, user_id):
    """Invalidate one user's cached entitlements (grant, revoke, expiry change)."""
    db.users.update_one({"_id": user_id}, {"$inc": {"rbac_version": 1}})


def _user_version(db, user_id):
    user = g.get("current_user") if has_request_context() else None
    if not user or user.get("_id") != user_id:
        user = db.users.find_one({"_id": user_id}, {"rbac_version": 1}) or {}
    return int(user.get("rbac_version") or 0)


# --- assignments and merge -----------------------------------------------------------------------------------------

def active_assignments(db, user_id, now=None):
    """Live assignment documents: `active` flag set, not revoked, not expired."""
    now = now or utcnow()
    query = {"user_id": user_id, "active": True, "revoked_at": None,
             "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}]}
    return list(db.role_assignments.find(query).sort("granted_at", 1))


def active_roles(db, user_id, now=None):
    """Role ids from the user's active assignments, oldest grant first, without duplicates (no default role)."""
    return list(dict.fromkeys(doc["role"] for doc in active_assignments(db, user_id, now)))


def merge(role_docs):
    """One value per registry feature from role documents (bool OR, limit max with None = unlimited winning)."""
    out = {}
    for key, entry in FEATURES.items():
        values = [doc.get("features", {}).get(key) for doc in role_docs]
        values = [v for v in values if isinstance(v, dict)]
        if not values:
            out[key] = entry["default"]
        elif entry["type"] == "bool":
            out[key] = any(v.get("enabled") is True for v in values)
        else:
            limits = [v.get("limit", 0) for v in values]
            out[key] = None if any(limit is None for limit in limits) else max(limits)
    return out


def compute(db, user_id, now=None, default_role=None):
    """Entitlements straight from the database (no cache). Returns (Entitlements, valid_until or None)."""
    now = now or utcnow()
    default_role = default_role or settings(db)["default_role"]
    assignments = active_assignments(db, user_id, now)
    assigned = list(dict.fromkeys(doc["role"] for doc in assignments))
    role_ids = assigned + ([default_role] if default_role not in assigned else [])
    docs = {doc["_id"]: doc for doc in db.roles.find({"_id": {"$in": role_ids}})}
    known = [r for r in role_ids if r in docs]
    ent = Entitlements(user_id=user_id, roles=tuple(known), features=merge([docs[r] for r in known]),
                       assigned=tuple(r for r in assigned if r in docs))
    expiries = [doc["expires_at"] for doc in assignments if doc.get("expires_at")]
    return ent, (min(expiries) if expiries else None)


def entitlements(user_id, db=None, now=None):
    """The user's effective entitlements, cached per request and per process (see module docstring)."""
    if db is None:
        from db.connection import get_db
        db = get_db()
    memo = g.setdefault("_entitlements", {}) if has_app_context() else {}
    cached = memo.get(user_id, _MISSING)
    if cached is not _MISSING:
        return cached

    current = settings(db)
    key = (user_id, current["version"], _user_version(db, user_id))
    ent = CACHE.get(key)
    if ent is None:
        now = now or utcnow()
        ent, valid_until = compute(db, user_id, now, current["default_role"])
        ttl = CACHE_TTL
        if valid_until is not None:
            ttl = min(ttl, (valid_until - now).total_seconds())
        CACHE.put(key, ent, ttl)
    memo[user_id] = ent
    return ent


def forget(user_id=None):
    """Drop the per-request memo (after a grant/revoke inside the same request)."""
    if has_app_context():
        memo = g.get("_entitlements")
        if memo is not None and user_id:
            memo.pop(user_id, None)
        elif memo is not None:
            memo.clear()
