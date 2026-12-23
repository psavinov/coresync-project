# Personal data: purpose, legal basis, retention (SR-21)

Built from the SR-01 data map, `docs/privacy/retention.md`, `util/account_deletion.py`,
`util/data_export.py`, `auth/consents.py`, `util/retention.py`. Bases: **C** contract (Art. 6(1)(b)) · **LI**
legitimate interest (6(1)(f)) · **Cons** consent (6(1)(a)) · **Exp** explicit consent (9(2)(a)) · **LO** legal
obligation (6(1)(c)). "Erase" = removed by the account-deletion cascade; "Export" = in Download my data.

| Data | Purpose | Basis | Retention | Erase | Export | Note |
|---|---|---|---|---|---|---|
| `users.email`, `name`, password hash, `token_version` | account, login, service mail | C | account life; inactive 24 mo | ✅ | ✅ (no hash) | |
| `users.date_of_birth` | 16+ age gate (I-13.11) | LO (LOPDGDD art. 7) / C | account life | ✅ | ✅ | Only the age check needs it; keep (re-check on DOB change is not built). Minimisation option: store only "16+ confirmed" + year. |
| `users.language`, `timezone`, `theme` | UI, reminder timing | C | account life | ✅ | ✅ | |
| `users.mfa`, passkeys, recovery hashes | security | C / 32 | account life | ✅ | ✅ (state only) | |
| `users.analytics_consent`, `ai_opt_in`, `subscribed_to_news`, `accepted_versions` | consent state | LO (Art. 7(1) proof) | account life | ✅ | ✅ | |
| `users.last_active_at`, `retention_warned_at` | retention schedule | LO (Art. 5(1)(e)) | account life | ✅ | ✅ | |
| `users.social_suspension`, warnings | moderation | LI / DSA | account life | ✅ | ✅ | escapes on re-signup: SF-015 |
| legacy `gender`, `age_range`, `location` | none (no longer collected) | — | purge pending (I-05.19/21) | ✅ | ✅ | `docs/privacy/retired-fields.md`; drop or justify |
| `profiles` (display name, handle, bio, pronouns, life stage, city) | community profile | C; Exp for matching | account life | ✅ | ✅ | private by default (`discoverable=False`, needs `matching_values` consent) |
| `values`, `goals`, `actions`, `action_logs` (free text, **SC risk**) | core service | C (user's own notes; SC only if the user writes it) | account life; archived 30 d | ✅ | ✅ | no just-in-time notice (SF-039) |
| `reports`, `reports.ai_summary` | progress reports; AI recap | C; Cons (`ai_suggestions`) | plan history + 30 d; recap dropped on withdrawal | ✅ | ✅ | |
| `ai_cache` | AI drafts | Cons | 24 h TTL | ✅ | ✅ | |
| matching (`match_candidates`), invites, contacts, blocks, cooldowns | social matching (**SC**) | Exp (`matching_values`) | 14 d / 30–90 d; purged on withdrawal | ✅ (social.erasure) | ✅ (contacts, invites sent) | DPIA missing: SF-035 |
| `conversations`, `messages` (encrypted) | chat | C | 90 d after contact ends | ✅ | ✅ (sent) | |
| abuse reports | moderation | LI / DSA | until handled | ✅ (filed) / unlinked | — | statement of reasons: SF-017 |
| `support_tickets` | support | C / LI | account life; **orphans: no expiry** | ✅ | ✅ | SF-036 |
| `sessions`, `login_devices`, `devices`, `email_tokens`, `webauthn_challenges` | security | C / Art. 32 | TTL (≤ 180 d) | ✅ | ✅ (no secrets) | |
| `calendar_feeds`, `webhooks`, `webhook_deliveries` | user-requested integrations | C | until revoked; deliveries 30 d | ✅ | ✅ | |
| `consents` | proof of consent | LO (Art. 7(1)) | account life | ✅ | ✅ | |
| notifications, preferences, digests, deliveries, reminders | in-app + email | C | 90 d / account life | ✅ | ✅ | |
| `suggestion_events`, `usage_counters`, `idempotency_keys`, `entity_changes`, `content_fingerprints`, `insight_dismissals` | product function, plan limits, undo | C / LI | 180 d / 1 y / TTL | ✅ | ✅ | `entity_changes` holds old/new titles (SC risk) for 1 y |
| `events` (analytics, actor = HMAC) | product analytics | Cons (identified); none without consent (no actor) | 13 mo; salt 90 d + overlap | ✅ (per salt) | ✅ | withdrawal keeps linked events: SF-037 |
| `error_events`, `csp_reports` | reliability, security | LI | 90 d / 30 d | user hash cleared | — | |
| `audit_log` | security evidence | LI / Art. 32 | **no TTL** | kept (Art. 17(3)(e)) | — | SF-036 |
| `deletion_ledger` | prove + re-apply erasure after restore | LO | 400 d | n/a (hash) | — | |
| Object storage (avatars, attachments) | profile picture, support | C | account life | ✅ (prefix) | ❌ avatar bytes | SF-021 |
| Redis (rate limits, job args incl. email) | abuse prevention, queues | LI / C | minutes–hours | n/a | — | |
| Access logs (gunicorn, proxy) | operations | LI | host rotation, not enforced | — | — | SF-001, SF-033 |
| Backups | disaster recovery | LI / Art. 32 | every run 35 days, then the first of each month until 1 year | via ledger on restore | — | SF-036, SF-023 |
| SMTP relay / recipients | service and marketing mail | C / Cons | relay's own | — | — | processor DPA: E-13.04 |

**Not collected (checked):** gender, age range, free-text location (retired); IP stored only hashed (consents,
audit) or transiently (rate limits, logs); no AI provider, push sender or Stripe receives data (not built).
