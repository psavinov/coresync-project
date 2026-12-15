"""Index definitions (plans/11 I-12.07).

Indexes are created by migrations (`migrations/versions/0001_initial_indexes.py`
and later ones). At runtime the API only *verifies* them and logs what's missing.
"""
import logging

from pymongo import ASCENDING, DESCENDING

log = logging.getLogger(__name__)

# (collection, keys, options) as of migration 0001. Later migrations add their own
# indexes and append them to EXPECTED_INDEXES so the runtime check knows about them.
INITIAL_INDEXES = [
    ("users", [("email", ASCENDING)], {"unique": True, "name": "uniq_email"}),  # BE-15
    ("values", [("user_id", ASCENDING)], {}),
    ("goals", [("user_id", ASCENDING), ("parent_goal_id", ASCENDING)], {}),
    ("actions", [("user_id", ASCENDING), ("goal_id", ASCENDING)], {}),
    ("notifications", [("user_id", ASCENDING), ("action_id", ASCENDING)], {"unique": True}),
    # BE-10: Mongo deletes skip records once they expire.
    ("notifications", [("expire_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_expire_at"}),
    # Refresh sessions (plans/03): looked up by user for logout-all, purged when expired.
    ("sessions", [("user_id", ASCENDING)], {}),
    ("sessions", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_session_expiry"}),
]

# 0002: per-user schedules (I-12.09)
SCHEDULE_INDEXES = [
    ("schedules", [("kind", ASCENDING), ("user_id", ASCENDING)], {"unique": True, "name": "uniq_kind_user"}),
    ("schedules", [("kind", ASCENDING), ("next_run_at", ASCENDING)], {"name": "kind_next_run"}),
]

# 0003: used ALTCHA challenges expire (I-13.08)
ALTCHA_INDEXES = [
    ("altcha_used", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_altcha_used"}),
]

# 0004: email link tokens (I-11.03)
EMAIL_TOKEN_INDEXES = [
    ("email_tokens", [("user_id", ASCENDING), ("purpose", ASCENDING)], {"name": "user_purpose"}),
    ("email_tokens", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_email_tokens"}),
]

# 0005: remembered login devices (I-11.05)
LOGIN_DEVICE_INDEXES = [
    ("login_devices", [("user_id", ASCENDING)], {"name": "user"}),
    ("login_devices", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_login_devices"}),
]

# 0006: grouped error events (I-12.12); groups expire 90 days after the last occurrence
ERROR_EVENT_INDEXES = [
    ("error_events", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_error_events"}),
    ("error_events", [("last_seen", DESCENDING)], {"name": "last_seen"}),
    ("error_events", [("source", ASCENDING), ("last_seen", DESCENDING)], {"name": "source_last_seen"}),
]

# 0007: analytics events (I-14.02): kept 13 months; salts deleted after their overlap window
ANALYTICS_INDEXES = [
    ("events", [("ts", ASCENDING)], {"expireAfterSeconds": 396 * 24 * 3600, "name": "ttl_events"}),
    ("events", [("name", ASCENDING), ("ts", ASCENDING)], {"name": "name_ts"}),
    ("events", [("actor", ASCENDING), ("ts", ASCENDING)], {"name": "actor_ts"}),
    ("analytics_salts", [("delete_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_analytics_salts"}),
]

# 0008: profiles split from users (I-05.01): handles are unique case-insensitively
PROFILE_INDEXES = [
    ("profiles", [("handle_lc", ASCENDING)], {"unique": True, "name": "uniq_handle_lc"}),
]

# 0009: consent audit trail (I-05.14): latest record per user and kind
CONSENT_INDEXES = [
    ("consents", [("user_id", ASCENDING), ("kind", ASCENDING), ("at", DESCENDING)], {"name": "user_kind_at"}),
]

# 0010: archive (I-04.05): restore finds an archive group, the purge job finds old archived items
ARCHIVE_INDEXES = [
    (collection, keys, {"name": name, "sparse": True})
    for collection in ("values", "goals", "actions")
    for keys, name in (
        ([("user_id", ASCENDING), ("archive_group", ASCENDING)], "user_archive_group"),
        ([("archived_at", ASCENDING)], "archived_at"),
    )
]

# 0011: suggestion templates (I-03.04): active templates by category / value / goal
SUGGESTION_INDEXES = [
    ("value_templates", [("active", ASCENDING), ("category", ASCENDING)], {"name": "active_category"}),
    ("goal_templates", [("value_keys", ASCENDING), ("active", ASCENDING)], {"name": "value_keys_active"}),
    ("action_templates", [("goal_template_ids", ASCENDING), ("active", ASCENDING)], {"name": "goal_ids_active"}),
]

# 0013: check-ins (I-02.01): one log per action occurrence; a user's logs by day for the report
ACTION_LOG_INDEXES = [
    ("action_logs", [("action_id", ASCENDING), ("occurrence_date", ASCENDING)], {"unique": True, "name": "uniq_action_occurrence"}),
    ("action_logs", [("user_id", ASCENDING), ("occurrence_date", ASCENDING)], {"name": "user_occurrence"}),
]

# 0016: next reminder per action (I-08.11); the worker scans by next_fire_at
REMINDER_SCHEDULE_INDEXES = [
    ("reminder_schedule", [("next_fire_at", ASCENDING)], {"name": "next_fire_at"}),
    ("reminder_schedule", [("user_id", ASCENDING)], {"name": "user_id"}),
]

# 0017: one delivery per (notification, channel) (I-11.06); the retry job scans failed ones by next_attempt_at
DELIVERY_INDEXES = [
    ("deliveries", [("notification_id", ASCENDING), ("channel", ASCENDING)], {"unique": True, "name": "uniq_notification_channel"}),
    ("deliveries", [("status", ASCENDING), ("next_attempt_at", ASCENDING)], {"name": "status_next_attempt"}),
    ("deliveries", [("user_id", ASCENDING)], {"name": "user_id"}),
]

# 0019: dismissed / snoozed insights (I-02.16): one per (user, code, entity); gone when `until` passes
INSIGHT_DISMISSAL_INDEXES = [
    ("insight_dismissals", [("user_id", ASCENDING), ("code", ASCENDING), ("entity_id", ASCENDING)],
     {"unique": True, "name": "uniq_user_code_entity"}),
    ("insight_dismissals", [("until", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_until"}),
]

# 0020: report snapshots (I-02.17): history per user, newest first
REPORT_INDEXES = [
    ("reports", [("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "user_created_desc"}),
    # I-02.21: one weekly snapshot per user and local week (the week's Sunday)
    ("reports", [("user_id", ASCENDING), ("week", ASCENDING)],
     {"unique": True, "partialFilterExpression": {"week": {"$type": "string"}}, "name": "uniq_user_week"}),
]

# 0021: in-app inbox (I-08.02) in the `notifications` name freed by 0015: paging newest first, dedupe, 90-day TTL
INBOX_INDEXES = [
    ("notifications", [("user_id", ASCENDING), ("_id", DESCENDING)], {"name": "user_id_desc"}),
    ("notifications", [("user_id", ASCENDING), ("dedupe_key", ASCENDING)],
     {"unique": True, "partialFilterExpression": {"dedupe_key": {"$type": "string"}}, "name": "uniq_user_dedupe"}),
    ("notifications", [("created_at", ASCENDING)], {"expireAfterSeconds": 90 * 24 * 3600, "name": "ttl_created_90d"}),
]

# 0014: change log (I-02.23): history per entity; entries expire after a year
CHANGE_LOG_INDEXES = [
    ("entity_changes", [("user_id", ASCENDING), ("entity_type", ASCENDING), ("entity_id", ASCENDING), ("at", ASCENDING)],
     {"name": "user_entity_at"}),
    ("entity_changes", [("at", ASCENDING)], {"expireAfterSeconds": 365 * 24 * 3600, "name": "ttl_entity_changes"}),
]

# 0015: `notifications` (reminder skips) renamed to `reminder_skips` (I-08.01); INITIAL_INDEXES keeps the old
# name because migration 0001 created them there and the rename carries them over.
REMINDER_SKIP_INDEXES = [
    ("reminder_skips", [("user_id", ASCENDING), ("action_id", ASCENDING)], {"unique": True}),
    ("reminder_skips", [("expire_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_expire_at"}),
]

# 0028: CSP violation groups (I-13.03), dropped 30 days after the last report
CSP_REPORT_INDEXES = [
    ("csp_reports", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_csp_reports"}),
    ("csp_reports", [("last_seen", DESCENDING)], {"name": "last_seen"}),
]

# 0029: suggestion events (I-03.10): shown / accepted / dismissed, kept 180 days, for ranking
SUGGESTION_EVENT_INDEXES = [
    ("suggestion_events", [("at", ASCENDING)], {"expireAfterSeconds": 180 * 24 * 3600, "name": "ttl_suggestion_events"}),
    ("suggestion_events", [("user_id", ASCENDING), ("kind", ASCENDING), ("event", ASCENDING)], {"name": "user_kind_event"}),
]

# 0030: RBAC (I-07.03, plans/07 §7.4). `roles` and `rbac_settings` are keyed by `_id` and need no extra index.
# A live assignment carries `active: true` (unset on revoke or lapse), so one user can't hold the same role twice
# at once while revoked history stays. Usage counters go 7 days after their period ends; the audit log is kept 2 years (0057, SF-036).
RBAC_INDEXES = [
    ("role_assignments", [("user_id", ASCENDING), ("role", ASCENDING)],
     {"unique": True, "partialFilterExpression": {"active": True}, "name": "uniq_active_user_role"}),
    ("role_assignments", [("user_id", ASCENDING), ("revoked_at", ASCENDING)], {"name": "user_revoked"}),
    ("role_assignments", [("role", ASCENDING), ("active", ASCENDING)], {"name": "role_active"}),
    ("usage_counters", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_usage_counters"}),
    ("usage_counters", [("user_id", ASCENDING)], {"name": "user"}),
    ("audit_log", [("at", DESCENDING)], {"name": "at"}),
    ("audit_log", [("actor", ASCENDING), ("at", DESCENDING)], {"name": "actor_at"}),
    ("audit_log", [("target_type", ASCENDING), ("target_id", ASCENDING), ("at", DESCENDING)], {"name": "target_at"}),
]
RBAC_COLLECTIONS = ("roles", "role_assignments", "rbac_settings", "usage_counters", "audit_log")
# 0034: feature flags (I-14.08), keyed by `_id`; no extra indexes.
FLAG_COLLECTIONS = ("flags", "flag_settings")
EXPERIMENT_COLLECTIONS = ("experiments",)
# 0037: support tickets (I-14.11): the admin list (newest activity first, by status / assignee) and lookups.
SUPPORT_INDEXES = [
    ("support_tickets", [("status", ASCENDING), ("last_message_at", DESCENDING)], {"name": "status_activity"}),
    ("support_tickets", [("assignee", ASCENDING), ("last_message_at", DESCENDING)], {"name": "assignee_activity"}),
    ("support_tickets", [("last_message_at", DESCENDING)], {"name": "activity"}),
    ("support_tickets", [("user_id", ASCENDING)], {"name": "user"}),
    ("support_tickets", [("email", ASCENDING)], {"name": "email"}),
    ("support_tickets", [("ref", ASCENDING)], {"unique": True, "name": "uniq_ref"}),
]
# 0039: passkeys (I-13.20): sign-in looks a credential up by its id; ceremony challenges expire after 5 minutes.
PASSKEY_INDEXES = [
    ("passkeys", [("credential_id", ASCENDING)], {"unique": True, "name": "uniq_credential"}),
    ("passkeys", [("user_id", ASCENDING), ("created_at", ASCENDING)], {"name": "user_created"}),
    ("webauthn_challenges", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_webauthn_challenge"}),
]
# 0047: matching job (I-06.08): profiles whose match list is due.
MATCHING_INDEXES = [
    ("profiles", [("matching_due_at", ASCENDING)], {"sparse": True, "name": "matching_due"}),
]
# 0046: content filters (I-06.10): same-text-to-many spam check; hashed text only, kept 7 days.
CONTENT_INDEXES = [
    ("content_fingerprints", [("user_id", ASCENDING), ("hash", ASCENDING), ("at", DESCENDING)], {"name": "sender_hash"}),
    ("content_fingerprints", [("recipient", ASCENDING)], {"name": "recipient"}),
    ("content_fingerprints", [("at", ASCENDING)], {"expireAfterSeconds": 7 * 24 * 3600, "name": "ttl_at"}),
]
# 0045: candidate generation (I-06.05): value_key → discoverable profiles (partial multikey index).
CANDIDATE_INDEXES = [
    ("profiles", [("derived.top_values", ASCENDING)], {"partialFilterExpression": {"social.discoverable": True},
                                                       "name": "value_index"}),
]
# 0044: k-anonymity (I-06.07): discoverable people per city.
ALIAS_INDEXES = [
    ("profiles", [("city_id", ASCENDING), ("social.discoverable", ASCENDING)], {"sparse": True, "name": "city_discoverable"}),
]
# 0043: social (I-06.01, plans/06 §6.3). Uniqueness that keeps the graph consistent: one pending invite and one
# active contact per unordered pair (`pair_key`), one block per direction, one cooldown per pair.
SOCIAL_INDEXES = [
    ("match_candidates", [("user_id", ASCENDING), ("score", DESCENDING)], {"name": "user_score"}),
    ("match_candidates", [("user_id", ASCENDING), ("candidate_id", ASCENDING)], {"unique": True, "name": "pair"}),
    ("match_candidates", [("candidate_id", ASCENDING)], {"name": "candidate"}),
    ("match_candidates", [("computed_at", ASCENDING)], {"expireAfterSeconds": 7 * 24 * 3600, "name": "ttl_computed"}),
    ("invites", [("pair_key", ASCENDING)], {"unique": True, "partialFilterExpression": {"status": "pending"},
                                            "name": "one_pending_per_pair"}),
    ("invites", [("to_user", ASCENDING), ("status", ASCENDING), ("created_at", DESCENDING)], {"name": "received"}),
    ("invites", [("from_user", ASCENDING), ("created_at", DESCENDING)], {"name": "sent"}),
    ("invites", [("status", ASCENDING), ("expires_at", ASCENDING)], {"name": "expiry"}),
    ("contacts", [("pair_key", ASCENDING)], {"unique": True, "partialFilterExpression": {"active": True},
                                             "name": "one_active_per_pair"}),
    ("contacts", [("users", ASCENDING), ("active", ASCENDING)], {"name": "users_active"}),
    ("blocks", [("blocker", ASCENDING), ("blocked", ASCENDING)], {"unique": True, "name": "blocker_blocked"}),
    ("blocks", [("blocked", ASCENDING)], {"name": "blocked"}),
    ("cooldowns", [("pair_key", ASCENDING)], {"unique": True, "name": "pair"}),
    ("cooldowns", [("users", ASCENDING)], {"name": "users"}),
    ("cooldowns", [("until", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_until"}),
    ("conversations", [("contact_id", ASCENDING)], {"unique": True, "name": "contact"}),
    ("conversations", [("participants", ASCENDING), ("last_message_at", DESCENDING)], {"name": "participant_recent"}),
    ("messages", [("conversation_id", ASCENDING), ("created_at", DESCENDING)], {"name": "conversation_recent"}),
    ("abuse_reports", [("status", ASCENDING), ("created_at", ASCENDING)], {"name": "queue"}),
    ("abuse_reports", [("target_user", ASCENDING), ("created_at", DESCENDING)], {"name": "target"}),
    ("abuse_reports", [("reporter", ASCENDING), ("created_at", DESCENDING)], {"name": "reporter"}),
]
# 0042: derived profile signals (I-05.20): the per-minute job finds profiles whose debounce window has passed.
DERIVED_INDEXES = [
    ("profiles", [("derived_due_at", ASCENDING)], {"sparse": True, "name": "derived_due"}),
]
# 0041: places (I-05.15): prefix search on normalised names (optionally by country), most populous first.
PLACE_INDEXES = [
    ("places", [("search", ASCENDING), ("population", DESCENDING)], {"name": "search_population"}),
    ("places", [("country", ASCENDING), ("search", ASCENDING)], {"name": "country_search"}),
    ("places", [("import_id", ASCENDING)], {"name": "import"}),
]
# 0040: object storage, GridFS backend (I-05.11): the standard GridFS indexes on its two collections.
STORAGE_INDEXES = [
    ("storage.files", [("filename", ASCENDING), ("uploadDate", ASCENDING)], {"name": "filename_upload"}),
    ("storage.chunks", [("files_id", ASCENDING), ("n", ASCENDING)], {"unique": True, "name": "files_n"}),
]
# 0038: the support mailbox (I-11.13) threads mail by the Message-IDs stored on ticket messages.
SUPPORT_THREAD_INDEXES = [
    ("support_tickets", [("messages.message_id", ASCENDING)], {"sparse": True, "name": "message_id"}),
]

# 0050: list-query review (I-12.19, `scripts/explain_queries.py`): the reads behind GET endpoints that scanned.
LIST_QUERY_INDEXES = [
    ("abuse_reports", [("created_at", DESCENDING), ("_id", DESCENDING)], {"name": "created"}),  # moderation list
    ("contacts", [("pair_key", ASCENDING), ("active", ASCENDING)], {"name": "pair_any"}),  # "ever contacts" (blocks)
    ("schedules", [("user_id", ASCENDING)], {"name": "user"}),                        # data export, erasure
    ("webauthn_challenges", [("user_id", ASCENDING)], {"name": "user"}),              # data export, erasure
    ("error_events", [("count", DESCENDING)], {"name": "count"}),                     # admin: most frequent first
    ("csp_reports", [("count", DESCENDING)], {"name": "count"}),
    ("csp_reports", [("directive", ASCENDING), ("last_seen", DESCENDING)], {"name": "directive_last_seen"}),
    ("value_templates", [("updated_at", DESCENDING)], {"name": "updated"}),           # catalogue cache version
    ("goal_templates", [("updated_at", DESCENDING)], {"name": "updated"}),
    ("action_templates", [("updated_at", DESCENDING)], {"name": "updated"}),
]

# 0051: Idempotency-Key records for creates (I-15.05), kept 24 h.
IDEMPOTENCY_INDEXES = [
    ("idempotency_keys", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_idempotency"}),
    ("idempotency_keys", [("user_id", ASCENDING)], {"name": "user"}),                 # erasure, data export
]

CALENDAR_FEED_INDEXES = [
    ("calendar_feeds", [("user_id", ASCENDING)], {"unique": True, "name": "user"}),   # I-15.08: one feed per user
]

DEVICE_INDEXES = [
    ("devices", [("token", ASCENDING)], {"unique": True, "name": "token"}),             # I-15.10: one per push token
    ("devices", [("user_id", ASCENDING), ("last_seen_at", DESCENDING)], {"name": "user_seen"}),
    ("devices", [("session_id", ASCENDING)], {"name": "session"}),                      # dropped when it ends
]

AI_CACHE_INDEXES = [
    ("ai_cache", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_ai_cache"}),   # I-16.01: 24 h
    ("ai_cache", [("user_id", ASCENDING)], {"name": "user"}),
]

WEBHOOK_INDEXES = [
    ("webhooks", [("user_id", ASCENDING), ("events", ASCENDING)], {"name": "user_events"}),       # I-15.13
    ("webhook_deliveries", [("webhook_id", ASCENDING), ("created_at", DESCENDING)], {"name": "webhook_log"}),
    ("webhook_deliveries", [("status", ASCENDING), ("next_attempt_at", ASCENDING)], {"name": "due"}),
    ("webhook_deliveries", [("user_id", ASCENDING)], {"name": "user"}),
    ("webhook_deliveries", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_webhook_deliveries"}),
]

# 0057: SF-036: the staff audit log is kept 2 years (`at` is when the entry was written).
AUDIT_LOG_KEEP_DAYS = 730
AUDIT_RETENTION_INDEXES = [
    ("audit_log", [("at", ASCENDING)], {"expireAfterSeconds": AUDIT_LOG_KEEP_DAYS * 86400, "name": "ttl_audit_log"}),
]
# 0059: billing (plan 10). One customer per Stripe id; subscriptions by user; webhook events kept a year.
BILLING_INDEXES = [
    ("billing_customers", [("stripe_customer_id", ASCENDING)], {"name": "stripe_customer", "unique": True}),
    ("subscriptions", [("user_id", ASCENDING), ("updated_at", DESCENDING)], {"name": "user_latest"}),
    ("subscriptions", [("status", ASCENDING)], {"name": "status"}),
    ("billing_events", [("processed_at", ASCENDING), ("received_at", ASCENDING)], {"name": "pending"}),
    ("billing_events", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_billing_events"}),
]
# 0062: SF-046: one CoreSync account per Google account (`sub`); accounts never signed in with Google have none.
GOOGLE_SUB_INDEXES = [
    ("users", [("google_sub", ASCENDING)], {"name": "uniq_google_sub", "unique": True, "sparse": True}),
]
# 0063: SF-042: one free trial per address (keyed email hash, no user id); kept 3 years.
TRIAL_CLAIM_INDEXES = [
    ("trial_claims", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl_trial_claims"}),
]

EXPECTED_INDEXES = ([spec for spec in INITIAL_INDEXES if spec[0] != "notifications"] + REMINDER_SKIP_INDEXES
                    + SCHEDULE_INDEXES + ALTCHA_INDEXES + EMAIL_TOKEN_INDEXES
                    + LOGIN_DEVICE_INDEXES + ERROR_EVENT_INDEXES + ANALYTICS_INDEXES + PROFILE_INDEXES
                    + CONSENT_INDEXES + ARCHIVE_INDEXES + SUGGESTION_INDEXES + ACTION_LOG_INDEXES + CHANGE_LOG_INDEXES
                    + REMINDER_SCHEDULE_INDEXES + DELIVERY_INDEXES
                    + INSIGHT_DISMISSAL_INDEXES + REPORT_INDEXES + INBOX_INDEXES + CSP_REPORT_INDEXES
                    + SUGGESTION_EVENT_INDEXES + RBAC_INDEXES + SUPPORT_INDEXES
                    + SUPPORT_THREAD_INDEXES + PASSKEY_INDEXES + STORAGE_INDEXES
                    + PLACE_INDEXES + DERIVED_INDEXES
                    + SOCIAL_INDEXES + ALIAS_INDEXES
                    + CANDIDATE_INDEXES + CONTENT_INDEXES
                    + MATCHING_INDEXES + LIST_QUERY_INDEXES + IDEMPOTENCY_INDEXES
                    + CALENDAR_FEED_INDEXES + DEVICE_INDEXES + AI_CACHE_INDEXES + WEBHOOK_INDEXES
                    + AUDIT_RETENTION_INDEXES + BILLING_INDEXES + GOOGLE_SUB_INDEXES
                    + TRIAL_CLAIM_INDEXES)


def create_indexes(db, specs):
    for collection, keys, options in specs:
        db[collection].create_index(keys, **options)


def drop_index(collection, name):
    """Drop an index if it's there (BI-012/B-105). Migration `down()`s must be idempotent like their `up()`s: an older
    migration that builds from a shared spec list can include an index a later migration owns and already dropped."""
    from pymongo.errors import OperationFailure
    try:
        collection.drop_index(name)
    except OperationFailure as exc:
        # NamespaceNotFound, IndexNotFound (mongomock gives no code, only Mongo's message)
        if exc.code not in (26, 27) and "index not found" not in str(exc).lower():
            raise


def missing_indexes(db, specs=None):
    """Specs whose key pattern doesn't exist on the collection."""
    missing = []
    for collection, keys, options in (EXPECTED_INDEXES if specs is None else specs):
        existing = [list(info["key"]) for info in db[collection].index_information().values()]
        if [list(k) for k in keys] not in [[list(k) for k in e] for e in existing]:
            missing.append((collection, keys, options))
    return missing


def verify_indexes(db):
    """Log (never fail) when expected indexes are missing, e.g. migrations weren't run."""
    try:
        missing = missing_indexes(db)
    except Exception as exc:
        log.error("Could not verify indexes: %s", exc)
        return
    for collection, keys, _ in missing:
        log.warning("Missing index on %s %s: run `python -m migrations upgrade`.", collection, keys)
