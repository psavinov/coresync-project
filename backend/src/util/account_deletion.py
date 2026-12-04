"""Account erasure (I-05.09, GDPR Art. 17): everything that belongs to or points at a user.

`erase_user_data(db, user_id, secret_key)` runs after the `users` document is gone (so a failure part-way never
leaves an account without its data, BE-08) and is idempotent, so it can simply be re-run.

* `user_id`-owned collections are deleted outright (OWNED_BY_USER_ID).
* `profiles` are keyed by the user id (`_id`).
* Analytics `events` never store the id: their `actor` is an HMAC with a rotating salt, so we recompute the actor
  for every salt still stored and delete those events.
* `error_events` keep only a hashed user on the latest sample: it's cleared.
"""
from analytics.tracking import SALTS_COLLECTION, actor_for
from util.logging_setup import user_hash

OWNED_BY_USER_ID = (
    "values", "goals", "actions", "action_logs", "entity_changes", "reminder_skips", "notifications",
    "reminder_schedule", "deliveries", "consents", "sessions", "email_tokens", "login_devices", "schedules",
    "reports", "insight_dismissals", "digests", "suggestion_events", "role_assignments", "usage_counters",
    "support_tickets", "passkeys", "webauthn_challenges",
)
OWNED_BY_ID = ("profiles", "notification_preferences")


def erase_user_data(db, user_id, secret_key, previous_secret_key=None, reason="request"):
    """Returns {collection: deleted count} (and `error_events` cleared). Records the erasure in the deletion ledger
    (I-12.14) first, so a restored backup can't bring the account back."""
    from util import deletion_ledger
    deletion_ledger.record(db, user_id, reason)
    counts = {name: db[name].delete_many({"user_id": user_id}).deleted_count for name in OWNED_BY_USER_ID}
    for name in OWNED_BY_ID:
        counts[name] = db[name].delete_many({"_id": user_id}).deleted_count
    actors = [actor_for(user_id, salt["secret"]) for salt in db[SALTS_COLLECTION].find({}, {"secret": 1})]
    counts["events"] = db.events.delete_many({"actor": {"$in": actors}}).deleted_count if actors else 0
    hashes = [user_hash(user_id, key) for key in (secret_key, previous_secret_key) if key]
    counts["error_events"] = db.error_events.update_many(
        {"last.user": {"$in": hashes}}, {"$unset": {"last.user": ""}}).modified_count
    return counts
