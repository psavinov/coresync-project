# Personal-data map and trust boundaries (SR-01)

Built from the code (`db/model/*`, `util/account_deletion.py` erasure registry, collection names in
`backend/src`), `docker-compose.yml` and outbound HTTP clients. Classes: **ID** identity · **C** contact ·
**SC** special-category risk (values/goals/notes can reveal health, religion, sexuality, family) · **B** behavioural ·
**F** financial · **S** security material · **FT** free text (may contain anything, incl. SC).

## Components and trust boundaries

```mermaid
flowchart LR
  subgraph Untrusted
    BR["Browser SPA / PWA"]; APP["Native apps (Capacitor)"]; CAL["Calendar clients"]; MAILIN["Inbound mail (support, bounces)"]; WHT["User webhook targets"]
  end
  subgraph Edge["Our hosts (docker-compose network)"]
    PX["proxy (nginx, TLS)"]; WEB["web (nginx, SPA + CSP)"]; API["api (gunicorn/Flask)"]; EV["events (SSE, gevent)"]
    WK["worker (Dramatiq)"]; SCH["scheduler"]; M[("MongoDB")]; R[("Redis")]; PF["postfix (outbound relay)"]
    MON["prometheus / grafana"]
  end
  G["Google Identity"]; FB["Facebook Graph (dormant)"]; S3["S3-compatible storage (optional)"]
  BR -->|HTTPS| PX --> API & EV
  BR --> WEB
  APP -->|HTTPS bearer + body refresh| PX
  CAL -->|token URL| PX
  API --> M & R; EV --> M & R; WK --> M & R; SCH --> R
  API -->|verify ID token| G
  API -.->|debug_token, /me| FB
  API & WK -->|objects| S3
  WK -->|SMTP| PF -->|internet| MAILIN
  WK -->|IMAP poll| MAILIN
  WK -->|signed POST| WHT
  MON --> API
```

Trust boundaries: (1) internet ↔ proxy/web; (2) proxy ↔ api/events (headers like `X-Forwarded-For` trusted only with
`TRUST_PROXY`); (3) app ↔ Mongo/Redis (credentials required outside dev, B-028); (4) worker ↔ inbound mail
(attacker-controlled content); (5) worker ↔ user webhook URLs (SSRF); (6) API ↔ Google/Facebook assertions;
(7) staff ↔ other users' data (`/api/v1/admin/*`); (8) operators ↔ logs, backups, metrics.

## Collections and personal-data fields

| Collection | Key personal fields | Classes | Retention / erasure |
|---|---|---|---|
| `users` | email, name, date_of_birth, language, timezone, source (google/facebook/password), password hash, token_version, mfa{secret (Fernet), recovery hashes}, passkey_handle, consents flags, ai_opt_in, analytics_consent, email_status, pending_email, social_suspension/warnings, last_active_at; legacy gender/age_range/location (purge pending, I-05.19/21) | ID, C, S, B | account lifetime; inactive 24 mo; erased on deletion |
| `profiles` | display_name, handle, bio (FT), pronouns (**SC**), intents, life_stage (**SC**: family), languages, country, city_id, focus areas, derived top values, social settings, avatar_key | ID, SC, FT | with account (`OWNED_BY_ID`) |
| `values`, `goals`, `actions` | titles (FT, **SC**), weights, deadlines, schedules | SC, FT, B | archived 30 d; with account |
| `action_logs` | check-ins per date, `note` (FT, **SC**) | SC, FT, B | with account |
| `reports` | snapshots of the above, `ai_summary` | SC, B | plan history limits; with account |
| `ai_cache` | generated drafts for one context (derived from SC data) | SC | TTL 24 h |
| `conversations`, `messages` (social chat) | message bodies + previews **encrypted** (I-13.19), participants | FT, SC, C | 90 d after contact ends; held while reported |
| `invites`, `match_candidates`, contacts, blocks, cooldowns, social reports | pair ids, aliases, report text (FT) | B, FT | 14 d / 30–90 d / moderation |
| `support_tickets` | email, messages (FT), app context, attachments | C, FT | with account; orphan tickets kept until staff delete (no expiry) |
| `sessions` | user_agent, created/last_used, refresh hash | S, B | TTL (expiry) |
| `login_devices` | sha256(user-agent) per user | B | 180 d |
| `devices` | push token, platform, app_version, locale, session_id | S, B | with session/account |
| `passkeys`, `webauthn_challenges` | credential id, public key, AAGUID, name | S | with account / TTL 5 min |
| `email_tokens` | sha256(token), purpose, pending email | S, C | TTL 1–24 h |
| `calendar_feeds` | sha256(token), Fernet(token) | S | until revoked; with account |
| `webhooks`, `webhook_deliveries` | user URLs, signing secret, payloads (may contain SC titles) | S, SC | deliveries 30 d |
| `consents` | document versions accepted, timestamps | ID | with account |
| `notifications`, `notification_preferences`, `digests`, `deliveries`, `reminder_*`, `schedules` | notice text, email delivery state | C, B | 90 d / with account |
| `suggestion_events`, `insight_dismissals`, `usage_counters`, `idempotency_keys`, `entity_changes`, `content_fingerprints` | per-user behaviour; change log contains old/new values (**SC**) | B, SC | 180 d / 1 y / TTL |
| `role_assignments`, `audit_log` | staff actor ids, hashed IP, before/after of admin changes | ID, S | audit kept (no TTL found) |
| `events` (analytics), `analytics_salts`, `metrics_daily` | pseudonymous actor hash, props | B | 13 mo; salts rotate |
| `error_events`, `csp_reports` | hashed user, URL origin+path, stack | B | 90 d / 30 d |
| `deletion_ledger` | proof of erasure | ID (minimal) | kept |
| Object storage (GridFS / S3) | avatars, support attachments, exports | ID, FT | with account (`_erase_objects`) |
| Redis | rate-limit keys (hashed subjects, raw IPs), queues (job args incl. email addresses/template params), pub/sub | C, B | short-lived |
| Logs (stdout) | app access log: route template + hashed user; **gunicorn and proxy access logs: raw path (user ids, URL tokens), IP, UA, Referer** → SF-001 | ID, S | host rotation ≤ 30 d (not enforced in repo) |

## Data leaving our hosts

| Recipient | What | Why / basis | Region |
|---|---|---|---|
| Google Identity | the ID token we receive is verified (public keys fetched); no user data sent | login (contract) | Google global |
| Facebook Graph (dormant, only if configured) | the user's FB access token; receives email + name | login (contract) | Meta global |
| SMTP relay / recipients' mail providers | email address, name, template params (may include goal titles in digests) | service emails (contract), marketing (consent) | relay's region (deployment-specific) |
| S3-compatible storage (optional backend) | avatars, attachments, exports | storage processor | deployment-specific |
| User-configured webhook URLs | event payloads (titles, check-ins) chosen by the user | user's instruction | anywhere |
| Calendar clients via feed URL | action titles and schedule | user's instruction | anywhere |
| AI provider | **none**: only the in-house rules engine exists (`ai/adapter.py`); hosted LLMs not built | — | — |
| Push (FCM/APNs) | **none yet**: tokens stored, sender not built | — | — |
| Stripe | email, name, language, our user id (customer metadata); subscription and invoices; billing address, tax id, payment details collected by Stripe itself. At erasure: customer deleted if no invoice was finalised, else contact details and user id cleared (SF-041) | contract (Art. 6(1)(b)); tax records: legal obligation (6(1)(c)) | Ireland / US (DPF, SCCs) |

## Privileged actors

| Actor | How granted | Reach |
|---|---|---|
| Admin (`admin.access`) | CLI role grant by user id only | all `/api/v1/admin/*`: roles, flags, settings, jobs, errors, CSP reports, metrics, experiments, support tickets + attachments, suggestion templates, user roles/cohorts |
| Moderator (`moderation.access`) | admin assigns role | social reports, user suspend/ban |
| Support | via admin role (no separate support role) | tickets incl. attachments |
| Operator / host root | infrastructure | Mongo, Redis, logs, backups, `SECRET_KEY`, encryption keys |
| CI | GitHub Actions (if used) / local `make check` | code + lockfiles; no prod secrets found in repo (gitleaks clean) |

## Comparison with RoPA and threat model

- **RoPA:** `docs/compliance/ropa.md` doesn't exist; it is planned as E-13.05 (⬜ not started). This map is its input. Not filed again as a finding (already tracked).
- **Threat model (`docs/security/threat-model.md`):** models social and billing as "not built"; social, AI coach,
  analytics/flags, mobile token endpoint, passkeys, webhooks, calendar feed, data import, support inbound mail and
  object storage have shipped since and were missing → refreshed in SR-02.
- Missing in both: gunicorn/proxy access logs as a personal-data store (SF-001); Facebook login as a third party (SF-004).
