"""Account erasure (I-05.09, GDPR Art. 17): everything that belongs to or points at a user.

`erase_user_data(db, user_id, secret_key)` runs after the `users` document is gone (so a failure part-way never
leaves an account without its data, BE-08) and is idempotent, so it can simply be re-run.

* `user_id`-owned collections are deleted outright (OWNED_BY_USER_ID).
* `profiles` are keyed by the user id (`_id`).
* Analytics `events` never store the id: their `actor` is an HMAC with a rotating salt, so we recompute the actor
  for every salt still stored and delete those events.
* `error_events` keep only a hashed user on the latest sample: it's cleared.
* Stored objects under the user's prefix (`storage.user_prefix`, avatars and later uploads, I-05.11) are deleted
  from whichever backend is configured.
"""
import logging

from analytics.tracking import SALTS_COLLECTION, actor_for
from util.logging_setup import user_hash

OWNED_BY_USER_ID = (
    "values", "goals", "actions", "action_logs", "entity_changes", "reminder_skips", "notifications",
    "reminder_schedule", "deliveries", "consents", "sessions", "email_tokens", "login_devices", "schedules",
    "reports", "insight_dismissals", "digests", "suggestion_events", "role_assignments", "usage_counters",
    "support_tickets", "passkeys", "webauthn_challenges", "content_fingerprints", "idempotency_keys",
    "calendar_feeds", "devices", "ai_cache", "webhooks", "webhook_deliveries", "subscriptions",
)
# billing_customers: plan 10; the subscription is cancelled at Stripe first (billing.service.cancel_for_deletion),
# invoices stay in Stripe as tax records.
OWNED_BY_ID = ("profiles", "notification_preferences", "billing_customers")


def erase_user_data(db, user_id, secret_key, previous_secret_key=None, reason="request"):
    """Returns {collection: deleted count} (and `error_events` cleared). Records the erasure in the deletion ledger
    (I-12.14) first, so a restored backup can't bring the account back."""
    from util import deletion_ledger
    deletion_ledger.record(db, user_id, reason)
    _cancel_billing(db, user_id)
    counts = {name: db[name].delete_many({"user_id": user_id}).deleted_count for name in OWNED_BY_USER_ID}
    for name in OWNED_BY_ID:
        counts[name] = db[name].delete_many({"_id": user_id}).deleted_count
    actors = [actor_for(user_id, salt["secret"]) for salt in db[SALTS_COLLECTION].find({}, {"secret": 1})]
    counts["events"] = db.events.delete_many({"actor": {"$in": actors}}).deleted_count if actors else 0
    hashes = [user_hash(user_id, key) for key in (secret_key, previous_secret_key) if key]
    counts["error_events"] = db.error_events.update_many(
        {"last.user": {"$in": hashes}}, {"$unset": {"last.user": ""}}).modified_count
    counts["objects"] = _erase_objects(user_id)
    from social.erasure import erase_social
    counts.update(erase_social(db, user_id))              # plan 06: invites, contacts, chats, blocks, …
    return counts


def _cancel_billing(db, user_id):
    """Best effort for erasures that didn't cancel first (retention): never leave a running charge unnoticed."""
    if not db.billing_customers.count_documents({"_id": user_id}, limit=1):
        return
    from billing.service import cancel_for_deletion
    try:
        cancel_for_deletion(db, user_id)
    except Exception:
        logging.getLogger(__name__).exception("could not cancel the Stripe subscription of an erased user: cancel it "
                                              "in the Stripe dashboard")


def _erase_objects(user_id):
    """The user's stored objects; logged (and re-done by a re-run) if the store is unreachable."""
    from storage import get_storage, user_prefix
    try:
        return get_storage().delete_prefix(user_prefix(user_id))
    except Exception:
        logging.getLogger(__name__).exception("could not erase stored objects of a deleted user; re-run erasure")
        return None
