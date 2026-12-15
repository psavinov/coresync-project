"""SF-043: `admin.call` audit entries stored the query string as sent, so support lookups
(`GET /api/v1/admin/accounts?email=…`) kept the looked-up address for the audit log's 2 years. Replace it with
"[redacted]", as new entries are written. Idempotent."""
from rbac.admin import PERSONAL_ARGS


def up(db):
    for arg in PERSONAL_ARGS:
        field = f"after.args.{arg}"
        db.audit_log.update_many({"action": "admin.call", field: {"$exists": True, "$ne": "[redacted]"}},
                                 {"$set": {field: "[redacted]"}})


def down(db):
    """The addresses are gone on purpose: nothing to restore."""
