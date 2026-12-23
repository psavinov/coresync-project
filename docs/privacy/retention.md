# Data retention schedule (I-13.12)

Enforced by MongoDB TTL indexes (`backend/src/db/indexes.py`) and the daily `apply_retention` job
(`backend/src/util/retention.py`, 04:00 UTC; `dry_run=True` reports without changing anything).

| Data | Kept | Enforced by |
|------|------|-------------|
| Account and everything in it (values, goals, actions, check-ins, profile, reports…) | While active; inactive accounts are warned at **18 months** and deleted at **24 months** (at least 30 days after the warning). Logging in or refreshing a session resets the clock. | `apply_retention` (`users.last_active_at`) |
| Account deleted by the user | Erased at once | `DELETE /users/<id>` → `util/account_deletion.py` |
| Archived values / goals / actions | 30 days after archiving | `purge_archived` job |
| Report snapshots beyond the plan's history (`reports.history.max_snapshots` / `max_age_days`: free 4 / 30 days, premium unlimited) | Hidden at once, deleted **30 days** later; an upgrade within those 30 days brings them back | `report/retention.py`: after each new snapshot and daily `apply_report_retention` (04:20 UTC) |
| Support tickets (`support_tickets`: messages, email, app context) | With the account: exported with it, erased on deletion. Tickets without an account (mail from non-users or unverified senders): **1 year** after the last message | `util/account_deletion.py` (`OWNED_BY_USER_ID`); `apply_retention` (SF-036) |
| Staff audit log (`audit_log`: staff actor and target ids, hashed IP, before/after of admin changes, the reason or note staff typed; never email addresses: SF-043) | **2 years** after the entry (longer only under a documented legal hold: copy the entries out first) | TTL `audit_log.at` (migration 0057, SF-036) |
| Billing account and subscriptions (`billing_customers`: Stripe customer id, email at first checkout, trial used, disputes; `subscriptions`: plan, status, dates, amount) | With the account; deleted at erasure (SF-041) | `account_deletion.OWNED_BY_ID` / `OWNED_BY_USER_ID` |
| Stripe webhook log (`billing_events`: event id and type, object id, no payload or user id) | 1 year | TTL `billing_events.expires_at` (migration 0059) |
| Stripe's copy (customer: email, name, language, billing address, `metadata.user_id`; invoices; payment details held by Stripe only) | Customer: while the account exists. At erasure it is deleted when no invoice was finalised, else minimised (contact details and `metadata.user_id` cleared; `billing.service.forget_customer`). Invoices: kept by Stripe as tax records for as long as Spanish tax and accounting law requires (up to 6 years; have the gestor confirm, E-10.20) | Stripe (processor; independent controller for fraud prevention and its own legal duties) |
| Free-trial claims (`trial_claims`: HMAC of the email address of an account that had the Premium trial, no user id; SF-042) | **3 years** after the trial started, also after the account is deleted (prevents a second trial by re-registering) | TTL `trial_claims.expires_at` (migration 0063) |
| Community chat messages | While the contact is active; once it is removed or blocked they're hidden from both at once and deleted **90 days** later (held while an abuse report between the two is open or under review) | `social/retention.py`: daily `purge_social_messages` (04:30 UTC) |
| Invites, cooldowns | Unanswered invites expire after 14 days; cooldowns end after 30–90 days | `expire_social_invites` (every 15 min), TTL `cooldowns.until` |
| Error events (hashed user only) | 90 days after last seen | TTL `error_events.expires_at` |
| CSP violation reports (no user data; URLs cut to origin + path) | 30 days after last seen | TTL `csp_reports.expires_at` |
| Analytics events (pseudonymous) | 13 months | TTL `events.ts`; salts rotate and expire |
| Daily product metrics (`metrics_daily`, aggregates only, no actors) | Kept | Rebuilt from `events` by the I-14.06 jobs |
| Suggestion events (shown / accepted / dismissed, per user) | 180 days; only per-template counts are kept after that | TTL `suggestion_events.at` |
| In-app notifications | 90 days | TTL `notifications.created_at` |
| AI draft cache (`ai_cache`: the draft for one exact context, per user) | 24 hours | TTL `ai_cache.expires_at` (I-16.01) |
| Weekly AI recaps (`reports.ai_summary`) | With their report snapshot; deleted at once when the user turns AI suggestions off | report retention; consent withdrawal (I-16.05, I-16.09) |
| Outgoing webhook delivery log (`webhook_deliveries`: payload, status, response code) | 30 days | TTL `webhook_deliveries.expires_at` (I-15.13) |
| Change log (`entity_changes`) | 1 year | TTL |
| Browser notification subscriptions (`devices`, platform `web`) | Until the switch is turned off, the session or account ends, or the push service reports them gone | with the session, on 404/410 |
| Sessions, email tokens, login devices, bot-check tokens | Until they expire | TTL |
| Reminder skips, insight dismissals | Until their end date | TTL |
| Delivery records | 90 days after the last update | `apply_retention` |
| Job run records | 30 days | `apply_retention` |
| Request logs (app log: route template + hashed user id; proxy/SPA nginx: method, path with URL tokens and user ids masked on both the `/api/v1` and legacy paths (SF-047), no query string, status, client IP, request id; no gunicorn access log, no Referer/User-Agent) | Rotated by size in the production override (`docker-compose.prod.yml`: 10 MB × 5 per container); `scripts/prune_container_logs.sh` (daily, host) deletes rotated files older than **30 days**. The client IP stays in the proxy log for incident response and is covered by the same 30 days | infrastructure (SF-001, SF-033) |
| Database backups (`scripts/backup.sh`) | Every run for **35 days**, then the first run of each month until **1 year**; never 400 days or more (the deletion ledger's TTL) | pruned by `backup.sh` itself (`scripts.backup_tool prune`, SF-036); off-site copies follow the same limits |

## Access and portability (I-05.10)

Settings › Security › **Download my data** (`GET /users/<id>/export`, 3 per hour per IP) returns a ZIP of JSON files:
the account (without the password hash), the profile and every collection erasure covers
(`util/account_deletion.OWNED_BY_USER_ID` / `OWNED_BY_ID`), plus the pseudonymous analytics events linked to the
user through the actor hash, and the user's community data (`social_contacts` by handle, `social_messages_sent`,
`social_invites_sent`; purged messages are gone). Session and e-mail-link secrets are left out. Built by `util/data_export.py`; a new
user-owned collection added to the erasure registry is exported automatically.
The stored profile picture is included as `avatar.webp` (SF-021).
