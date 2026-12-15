"""Insert-only audit log (I-07.11, plans/07 §7.4/§7.6): who changed roles, assignments and settings.

Only `record()` writes, and it only inserts: nothing in the code updates or deletes `audit_log` entries (except the
TTL and the one-off SF-043 migration that redacted emails). Entries hold ids, never emails or other personal data
(`rbac.admin.PERSONAL_ARGS` are redacted from recorded query strings); the client IP is stored as a keyed hash. Free text
staff type themselves (`reason`, `note`) is kept as written.
"""
import hashlib
import hmac

from util.time_util import utcnow

COLLECTION = "audit_log"


def ip_hash(ip, secret):
    if not ip or not secret:
        return None
    return hmac.new(secret.encode(), str(ip).encode(), hashlib.sha256).hexdigest()[:16]


def record(db, actor, action, target_type, target_id, before=None, after=None, ip=None, secret=None, now=None):
    """Append one entry; returns it. `actor` is "user:<id>", "cli:<os-user>@<host>" or "system:<what>"."""
    entry = {"actor": actor, "action": action, "target_type": target_type, "target_id": target_id,
             "before": before, "after": after, "at": now or utcnow(), "ip_hash": ip_hash(ip, secret)}
    db[COLLECTION].insert_one(entry)
    return entry
