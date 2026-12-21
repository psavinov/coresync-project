"""Deletion cascade completeness (I-13.13, GDPR Art. 17): every collection the backend uses is either erased for a
deleted user (util/account_deletion) or explicitly listed here as holding no user data. A new collection fails this
test until it is classified, and a document referencing the user in each owned collection must be gone after
`DELETE /users/<id>`.

Collections are found two ways: a static scan of backend/src (``db.<name>.``, ``db["<name>"]``, ``NAME = "<name>"``
constants used as ``db[NAME]``, index specs) and the collections the migrations create on an empty database.
"""
import json
import re
from pathlib import Path

from migrations.runner import MigrationRunner
from util.account_deletion import OWNED_BY_ID, OWNED_BY_USER_ID

SRC = Path(__file__).resolve().parents[1] / "src"

# Not per-user data, or user data that is anonymised rather than keyed by the user id (with the reason).
NOT_USER_DATA = {
    "value_templates": "suggestion catalogue",
    "ai_priors": "global done rate per repeat rule for slip risk (I-16.14): aggregate counts, no user ids",
    "signup_invites": "beta invite codes and their use counts (BR-19); no user ids",
    "goal_templates": "suggestion catalogue",
    "action_templates": "suggestion catalogue",
    "analytics_salts": "rotating salts; events are found through them",
    "events": "analytics: actor is an HMAC, erased by recomputing it per salt",
    "metrics_daily": "aggregate counts per day, no actors or user ids (I-14.06)",
    "plan_stats": "one aggregate document of counts and per-user statistics, no user ids (OB-12)",
    "error_events": "client errors: only a hashed user on the latest sample, cleared on erasure",
    "csp_reports": "CSP violation groups (I-13.03): anonymous, URLs cut to origin + path",
    "altcha_used": "spent captcha challenges, no user",
    "deletion_ledger": "hashes of deleted ids (I-12.14), no id",
    "schema_migrations": "applied migrations",
    "migration_locks": "migration runner lock",
    "job_runs": "job bookkeeping, no user",
    "roles": "RBAC role definitions (I-07.03), no user",
    "rbac_settings": "global RBAC settings, no user",
    "flags": "feature flag definitions (I-14.08); targeting by locale/role/cohort only, no user ids",
    "experiments": "experiment definitions (I-14.10); exposures are pseudonymous analytics events",
    "flag_settings": "flag cache version, no user",
    "audit_log": "insert-only security audit trail (I-07.03): ids only, IP hashed; kept as evidence (Art. 17(3)(e))",
    "places": "GeoNames city list (I-05.15), no user data",
    "storage.files": "object storage (I-05.11): per-user objects live under u/<id>/ and are erased by prefix",
    "storage.chunks": "object storage (I-05.11): chunks of storage.files, erased with them",
    # Social (plan 06): erased by social.erasure.erase_social (rows keyed by two users, not user_id); tested there.
    "match_candidates": "social: erased by social.erasure (user_id or candidate_id)",
    "invites": "social: erased by social.erasure (from_user or to_user)",
    "contacts": "social: erased by social.erasure (users)",
    "blocks": "social: erased by social.erasure (blocker or blocked)",
    "cooldowns": "social: erased by social.erasure (users)",
    "conversations": "social: erased by social.erasure (participants)",
    "messages": "social: erased by social.erasure (via the user's conversations)",
    "abuse_reports": "social: erased by social.erasure (filed); reports about the user are unlinked",
    "billing_events": "plan 10: Stripe event ids and types for webhook idempotency, no user id or payload; TTL 1 year",
    "trial_claims": "SF-042: HMAC of an address that had the free trial, no user id; kept after erasure on purpose; TTL 3 years",
    "plans_catalog": "plan 10: products and prices synced from Stripe, no user",
    "billing_settings": "plan 10: Stripe tax rate and portal configuration ids, no user",
}
CLASSIFIED = set(OWNED_BY_USER_ID) | set(OWNED_BY_ID) | {"users"} | set(NOT_USER_DATA)

PATTERNS = (
    r"\bdb\.([a-z][a-z_]+)\.[a-z_]+\(",
    r"get_db\(\)\.([a-z][a-z_]+)\.",
    r"\bdb\[\s*[\"']([a-z][a-z_]+)[\"']\s*\]",
)
INDEX_SPEC = re.compile(r"^\s*\(\s*[\"']([a-z][a-z_]+)[\"']\s*,\s*\[", re.M)   # ("collection", [keys], {...})
DB_CONSTANT_USE = re.compile(r"\b(?:db|get_db\(\))\[\s*(?:[a-z_]+\.)?([A-Z][A-Z_]*)\s*\]")
CONSTANT = re.compile(r"^([A-Z][A-Z_]*)\s*=\s*[\"']([a-z][a-z_]+)[\"']", re.M)
NOT_COLLECTIONS = {"find", "insert", "update", "delete", "client"}   # method names caught by the loose patterns


def static_collections():
    found = set()
    for path in SRC.rglob("*.py"):
        if "frontend" in path.parts:
            continue
        text = path.read_text()
        for pattern in PATTERNS:
            found.update(re.findall(pattern, text, re.M))
        if "db" in path.parts or "migrations" in path.parts:
            found.update(INDEX_SPEC.findall(text))
        used = set(DB_CONSTANT_USE.findall(text))
        found.update(value for name, value in CONSTANT.findall(text) if name in used)
    return found - NOT_COLLECTIONS


def test_every_collection_is_classified(db):
    MigrationRunner(db).upgrade()
    collections = static_collections() | set(db.list_collection_names())
    unclassified = sorted(collections - CLASSIFIED)
    assert not unclassified, (
        f"classify {unclassified}: add user-owned ones to util/account_deletion.OWNED_BY_USER_ID / OWNED_BY_ID, "
        "or to NOT_USER_DATA here with the reason")


def test_the_scan_sees_the_known_collections():
    found = static_collections()
    assert {"values", "goals", "actions", "action_logs", "sessions", "reports", "deletion_ledger"} <= found


def test_every_owned_collection_is_emptied_for_the_user(client, db, headers, other_user):
    def doc(name, uid):
        """A document owned by `uid`, with distinct values for every field a unique index covers."""
        fields = {key for spec in db[name].index_information().values() if spec.get("unique")
                  for key, _ in spec["key"] if key not in ("_id", "user_id")}
        unique = {field: f"{field}-{uid}" for field in fields}
        return {"_id": uid, **unique} if name in OWNED_BY_ID else {"_id": f"{name}-{uid}", "user_id": uid, **unique}

    for name in OWNED_BY_USER_ID:
        db[name].insert_many([doc(name, "u1"), doc(name, "u2")])
    for name in OWNED_BY_ID:
        db[name].insert_many([doc(name, "u1"), doc(name, "u2")])
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200
    for name in db.list_collection_names():
        leftovers = [doc for doc in db[name].find() if '"u1"' in json.dumps(doc, default=str)]
        assert not leftovers, (name, leftovers)
    for name in OWNED_BY_USER_ID:
        assert db[name].count_documents({"user_id": "u2"}) == 1, name             # others untouched
    for name in OWNED_BY_ID:
        assert db[name].count_documents({"_id": "u2"}) == 1, name
