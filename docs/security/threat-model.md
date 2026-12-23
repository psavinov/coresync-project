# Threat model (STRIDE): auth & sessions, social, billing

I-13.14, plans/13 §13.4. **Status:** reviewed and signed off by the owners, then refreshed
(security review SR-02: features shipped since, LINDDUN privacy pass, top-10 abuse cases, assumptions; sections 4–7).
Update it with every major feature (billing, hosted AI, public API) and at least yearly.

Scope and state of the code:

| Area | State | How it's modelled here |
|------|-------|------------------------|
| Auth & sessions | built (sign-up, login, Google, refresh cookie, email links, sessions, admin gate) | from the code; controls cite files |
| Live notifications (SSE), email delivery | built | only where they touch auth |
| Social (plan 06) | **built** since (matching, invites, contacts, encrypted chat, blocks, reports, moderation) | section 2 keeps the required controls; verified in review SR-12 |
| Billing (plan 10) | **built** (`backend/src/billing/`), off in the beta (`BILLING_ENABLED`); reviewed (SF-041, SF-042) | section 3, from the code |
| AI coach, analytics/flags, mobile token endpoint, devices, passkeys, webhooks, calendar feed, data import, support inbox, object storage | built later | section 4 (added) |

Each threat has a status: ✅ mitigated (control exists, cited), 🟨 partial, ❌ gap → a tracked issue
(task `I-xx.yy`/`E-xx.yy` or bug `B-NNN`). Gaps are summarised at the end.

## Assets

| Asset | Why it matters |
|-------|----------------|
| Account control (password, refresh session, access token) | everything else follows from it |
| Personal goals, values, check-ins, notes, reports | private self-reflection data; embarrassing or harmful if exposed |
| Email address, date of birth, city, (later) social profile | personal data under GDPR |
| Admin access (error events, later moderation and roles) | reads other users' data |
| Social graph and messages (later) | safety: harassment, stalking, de-anonymisation |
| Subscription state and entitlements (later) | revenue; fraud |
| `SECRET_KEY`, SMTP/IMAP passwords, backups and their passphrase | forge tokens and links, send as us, read everything |
| Monitoring stack (Grafana, Prometheus, Alertmanager, exporters, `METRICS_TOKEN`, the business exporter's read-only Mongo user) | shows the state of the system and aggregate KPIs; a stolen token or Grafana session reads metrics, a weak exporter credential reads data (OB-12, OB-19, OB-20) |

## Trust boundaries and data flows

```mermaid
flowchart LR
  subgraph Browser["Browser (untrusted)"]
    SPA["SPA (nginx, strict CSP)"]
  end
  subgraph Edge["Our hosts"]
    API["API (Flask/gunicorn)"]
    EV["Events service (SSE)"]
    W["Worker + scheduler (Dramatiq)"]
    M[("MongoDB")]
    R[("Redis: rate limits, queues, pub/sub")]
  end
  G["Google Identity"]
  SMTP["SMTP relay"]
  IMAP["Bounce mailbox (IMAP)"]
  ST["Stripe (billing, off in beta)"]
  SPA -- "HTTPS JSON + Bearer access token" --> API
  SPA -- "POST /auth/refresh: httpOnly cookie + X-CoreSync-Client" --> API
  SPA -- "GET /events/stream (Bearer)" --> EV
  SPA -- "ID token (GSI)" --> G
  API -- "verify ID token (aud = our client id)" --> G
  API --> M & R
  EV --> M & R
  W --> M & R
  W -- "templated email, VERP return path" --> SMTP
  W -- "read DSNs / ARF" --> IMAP
  ST -. "signed webhooks (later)" .-> API
  SPA -. "Checkout / portal redirect (later)" .-> ST
```

Boundaries that matter: browser ↔ API (everything the browser sends is attacker-controlled), Google/Stripe ↔ API
(third-party assertions must be verified), inbound mail ↔ worker (bounce/complaint reports are attacker-forgeable),
and staff ↔ other users' data (admin endpoints).

### Auth and session flow

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as MongoDB
  B->>A: POST /auth/login (Basic email:password)
  A->>D: user by email; bcrypt check (dummy hash when unknown)
  A->>D: sessions.insert {current_hash = sha256(secret), expires_at}
  A-->>B: access token (JWT HS256, 15 min, sub, ver, sid, kid) + Set-Cookie __Secure-cs_refresh=<sid>.<secret> (HttpOnly, Secure, SameSite=Lax, Path=/auth)
  Note over B: access token kept in memory only
  B->>A: GET /users/:id/... (Authorization: Bearer)
  A->>D: user by sub; check ver == token_version; session sid still active
  B->>A: POST /auth/refresh (cookie + X-CoreSync-Client; Origin checked)
  A->>D: compare sha256(secret) with current_hash → rotate; previous hash accepted 30 s; any older secret = replay → session revoked
  A-->>B: new access token + rotated cookie
```

## 1. Auth and sessions (built)

| # | STRIDE | Threat | Controls in place | Status |
|---|--------|--------|-------------------|--------|
| A1 | Spoofing | Credential stuffing / password spraying against `/auth/login` | bcrypt (cost 12); per-IP sliding-window limit 10/min shared via Redis (`util/rate_limit.py`); same error and timing for unknown users (`_DUMMY_HASH`); new-device login email (`auth/security_alerts.py`); per-account limit of 20 failures / 15 min across all IPs, keyed by the hashed email, cleared on success (B-019) | ✅ |
| A2 | Spoofing | Weak or breached passwords | zxcvbn score ≥ 2 plus a local SHA-1 blocklist of leaked passwords, at sign-up, reset and change (`util/passwords.py`) | ✅ |
| A3 | Spoofing | Bots creating accounts | ALTCHA proof of work + honeypot + minimum fill time (`util/bot_protection.py`), disposable-domain blocklist (`util/email_domains.py`) | ✅ |
| A4 | Spoofing | Forged Google sign-in | `id_token.verify_oauth2_token` with our client id as audience; requires `email_verified` (`auth/auth_controller.google`) | ✅ |
| A5 | Spoofing | Account pre-hijacking: attacker signs up with the victim's email first | a verified Google login on an unverified password account revokes that password and its sessions (BE-15) | ✅ |
| A6 | Spoofing | Stolen refresh cookie replayed | cookie HttpOnly/Secure/SameSite=Lax/Path=/auth; only sha256 stored; rotation on every refresh with replay detection that revokes the session (`auth/sessions.py`) | ✅ |
| A7 | Spoofing | Stolen access token (XSS, logs) | 15-minute lifetime, held in memory only (never localStorage); enforced CSP with no `unsafe-inline` (I-13.02); `sid` check so logout kills it at once; `ver` bump revokes all | ✅ |
| A8 | Spoofing | Forged JWT | HS256 with `SECRET_KEY` ≥ 32 chars, leaked/default keys refused at start-up (`config.py`); `kid` + dual-key rotation (I-13.18, runbook) | ✅ |
| A9 | Tampering | CSRF on cookie endpoints (`/auth/refresh`, `/auth/logout*`) | custom header `X-CoreSync-Client` required + Origin allowlist (`require_same_origin_client`); other endpoints use Bearer tokens, not cookies | ✅ |
| A10 | Tampering | Mass assignment on profile update (`email_verified`, `token_version`, `source`) | `UserUpdate` allowlist model (`db/model/user.py`) | ✅ |
| A11 | Tampering / Elevation | IDOR: reading or changing another user's values/goals/actions | `token_required` rejects a path `user_id` ≠ token `sub` (403); queries filter by `user_id` (e.g. `_owned_action`) | ✅ (keep for every new route; the RBAC wiring checklist I-07.14 re-checks) |
| A12 | Spoofing | Password-reset / verification link guessed or reused | 32-byte random tokens, only the hash stored, single use, TTL 1 h (reset) / 24 h, new token invalidates older ones (`auth/email_tokens.py`); reset bumps `token_version` and ends other sessions | ✅ |
| A13 | Spoofing / Elevation | **Account takeover via email change**: with a stolen access token (or an unlocked device) the attacker changes the email, then resets the password to the new address | changing the email needs a fresh login and is capped per account (I-13.06, SF-008); the new address takes over only after its link is opened; the old address is told at once and can cancel | ✅ **I-13.06**, **B-018** |
| A14 | Elevation | Sign up first with an address listed in `ADMIN_EMAILS` and become staff | interim gate required `email_verified` (fixed); replaced by the `admin` role (granted by user id via CLI only) with recent login, rate limit, audit (I-07.09) | ✅ **B-017**, I-07.09 |
| A15 | Elevation | Staff account taken over → reads everyone's errors (later moderation, roles) | staff = `admin` role (CLI grant only); staff API needs MFA + a session that passed it, recent login, rate limit, audit | ✅ I-13.04, I-13.05, I-07.09 |
| A16 | Repudiation | User or staff denies an action (password change, deletion, admin read) | security emails for new device and password change; structured logs with request ids; deletion ledger (I-12.14); `admin_required` writes an `admin.call` audit entry for every staff call, changes add before/after (`rbac/audit.py`) | ✅ |
| A17 | Info disclosure | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| A18 | Info disclosure | Tokens, emails or passwords in logs / error reports | log redaction (`util/logging_setup.py`), client error messages scrubbed (`test_client_error_redacts_and_validates`), refresh secret never logged | ✅ |
| A19 | Info disclosure | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| A20 | DoS | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| A21 | Spoofing | Forged bounce/complaint reports flag or unsubscribe a victim | VERP return path carries an HMAC of the user id (`email_delivery/bounces.py`, `complaints.py`); reports without a valid signature are ignored (`unsigned`), the recipient address is never trusted (B-020) | ✅ |
| A22 | Tampering | One-click unsubscribe link forged for other users | HMAC-signed links, dual-key during rotation (`email_delivery/unsubscribe.py`) | ✅ |
| A23 | Spoofing | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |

## 2. Social (plan 06; built, reviewed in SR-12, switched off for the beta)

Data flow: discoverable users → matching job (inverted index by value) → anonymous match cards → invite →
accept → contact → chat (REST polling first). The controls below were required before the matching tasks could ship.

| # | STRIDE | Threat | Required control | Task |
|---|--------|--------|------------------|------|
| S1 | Info disclosure | De-anonymising a match card (rare value + city + age band → a real person) | per-pair aliases, k-anonymity on shown attributes, city never finer than configured | I-06.07 |
| S2 | Info disclosure / Tampering | Enumerating or replaying user ids from cards and invites | opaque, signed, per-viewer references; never raw user ids in social responses | I-06.02 |
| S3 | Spoofing | Fake profiles / sock puppets to fish for matches | eligibility checks (verified email, account age, some real usage) before discoverable | I-06.04 |
| S4 | DoS / Harassment | Invite spam, repeated invites after decline | per-account and per-IP limits on invites, cooldowns after decline/withdraw, gating by plan | I-06.11, I-06.13, I-07.06 |
| S5 | Harassment | Unwanted contact continues | block hides both ways and stops matching; blocks checked on every social read/write | I-06.03, I-06.15 |
| S6 | Tampering | Abusive or illegal content in invites/messages | content filters (links, contact details, slurs), report → auto-hide → auto-suspend thresholds, moderation queue with statements of reasons (DSA) | I-06.10, I-06.18, I-06.19 |
| S7 | Info disclosure | Chat messages read by staff or leaked from backups | field-level encryption, staff access only through audited moderation, retention purge | I-13.19, I-06.24, I-07.10 |
| S8 | Repudiation | Reporter or reported user disputes what was said | moderation keeps the reported message snapshot + audit trail | I-06.18, I-06.19 |
| S9 | Elevation | Moderator abuses access | moderator role with MFA, every moderation action audited | I-13.05, I-07.10 |
| S10 | Info disclosure | Matching inferring sensitive traits (health, religion values) | value catalogue marks sensitive values; never shown on cards without opt-in; DPIA | I-06.07, plans/13 §13.2 DPIA |

## 3. Billing (plan 10, Stripe; built, reviewed)

Data flow: SPA → `POST /billing/checkout-session` → redirect to Stripe Checkout (card data never touches us; no Stripe
script on our pages) → Stripe webhooks (`/billing/webhook`, signature + event id stored first) → worker re-reads the
subscription from Stripe → RBAC role (`source: billing`); daily reconciliation against Stripe. Personal data sent to
Stripe: email, name, language, our user id in `metadata` (privacy policy, `docs/privacy/retention.md`).

| # | STRIDE | Threat | Required control | Task |
|---|--------|--------|------------------|------|
| B1 | Spoofing | Forged webhook grants a paid plan | verify `Stripe-Signature` with the endpoint secret and a timestamp tolerance; reject unsigned | E-10.08 |
| B2 | Tampering | Replayed or out-of-order webhooks downgrade/upgrade wrongly | idempotency by event id, apply by subscription state + `created`, never by arrival order | E-10.08, E-10.09 |
| B3 | Tampering | Client chooses its own price or plan | server maps plan → Stripe price id; client sends a plan key only; entitlements derived server-side | E-10.06, E-10.09 |
| B4 | Elevation | Entitlements trusted from the client | every gated endpoint checks `requires_feature`/`check_limit` server-side; UI hiding is cosmetic | I-07.06, I-07.14 |
| B5 | Repudiation | "I cancelled" / chargeback disputes | keep Stripe event log + our audit of role changes; receipts and cancellation emails | E-10.15, I-07.10 |
| B6 | DoS | Webhook backlog delays access after payment | webhooks enqueued as jobs; backlog runbook (`docs/runbooks/job-backlog.md`); reconciliation job fixes drift | E-10.10 |
| B7 | Info disclosure | Card data or Stripe secret keys exposed | Checkout/portal hosted by Stripe, reached by redirect (PCI SAQ A; no CSP origin needed); keys only in the secret store, rotation in the secrets runbook; config refuses a live key in dev mode | E-10.02 |
| B8 | Tampering | Deleting the account leaves a live subscription (keeps charging) | deletion cancels the subscription first | E-10.16 |
| B9 | Info disclosure (privacy) | Erased user stays identifiable in Stripe | erasure deletes the Stripe customer when no invoice was finalised, else clears its contact details and `metadata.user_id` | SF-041 |
| B10 | Elevation (abuse) | Free trial again by deleting and re-creating the account | keyed hash of the trial's email address kept 3 years (`trial_claims`) | SF-042 |
| B11 | Elevation (abuse) | Refund or chargeback keeps the paid role | full refund or lost dispute cancels the subscription and ends the role; disputes flagged | SF-042 |

## Gaps and issues

| Gap | Severity | Tracked in | Status |
|-----|----------|------------|--------|
| Email change without re-auth (A13) | high | I-13.06 (+ I-07.08) | ✅ fixed |
| Old address not notified, switch is immediate (A13) | high | **B-018** | ✅ fixed (pending change confirmed by link; old address notified with a cancel link) |
| No per-account login throttling (A1) | medium | **B-019** | fixed |
| Forged DSN/ARF accepted by recipient address (A21) | medium | **B-020** | fixed |
| Unverified `ADMIN_EMAILS` address became staff (A14) | high | **B-017** (new) | ✅ fixed |
| No MFA for staff (A15) | high before any moderation ships | I-13.04, I-13.05 | ✅ fixed |
| No admin audit log (A16) | medium | I-07.10 | ✅ built (`rbac/audit.py`, every admin call) |
| CSP violation reports not collected | low | I-13.03 | ✅ fixed (`POST /api/v1/csp-reports`, staff list at `/api/v1/admin/csp-reports`) |
| Social controls S1–S10 | blocking for plan 06 | tasks above | ✅ built and reviewed (SR-12); 🟨 the DPIA (S10) is pending and Community stays off until it is signed; other open items are withheld |
| Billing controls B1–B11 | blocking for plan 10 | tasks above | ✅ built and reviewed (SF-041, SF-042) |

Next review: before billing or Community is switched on, when a hosted AI provider is added, and at least yearly. The
ASVS L2 self-assessment (I-13.15) uses this document as input.

## 4. Features shipped later (SR-02)

All reviews named below (SR-NN) are done.

Inventory: `plans/Security/inventory/` (routes, data map). New trust boundaries: native apps ↔ token
endpoint; calendar clients ↔ feed URL; worker ↔ user webhook URLs; worker ↔ support mailbox (inbound mail); staff ↔
flags/support tickets; operators ↔ access logs.

| # | STRIDE | Threat | Controls in place | Status / review |
|---|--------|--------|-------------------|-----------------|
| N1 | Spoofing | Refresh token stolen from a native app or a web page using `/auth/token` | body transport only for `client: ios/android`; `Origin` outside `token_endpoint_origins` refused; sessions bound to their transport; rotation + reuse detection (`auth/token_endpoint.py`, `auth/sessions.py`) | ✅ SR-05 |
| N2 | Spoofing | Passkey assertion replay / cloned authenticator / wrong RP | one-time challenges (5 min), RP ID + origin checked, UV required, sign-count check by py_webauthn, random user handle (`auth/passkeys.py`) | ✅ SR-04 |
| N3 | Spoofing | TOTP code replay or brute force | step replay blocked atomically (`mfa.last_step`), 5 failures / 15 min per account, recovery codes stored as bcrypt hashes and single use (`auth/mfa.py`) | ✅ SR-04 |
| N4 | Elevation | Staff tools (flags, support tickets + attachments, metrics, roles) misused by a taken-over staff account | `admin_required`: IP allowlist, feature, MFA claim, 15-min login, per-staff rate limit, audit of every call | ✅ SR-06 re-checks per route |
| N5 | Info disclosure | Calendar feed URL leaks (shared calendar, logs) → schedule and action titles | 256-bit token, stored as hash + Fernet, revocable, read-only; the proxy and SPA logs mask the token | ✅ **SF-001**, **SF-047** fixed |
| N6 | Tampering / Info disclosure | SSRF through user webhook URLs (cloud metadata, internal Redis/Mongo) | https only, no credentials, host must resolve to global addresses (`webhooks/service.check_url`); delivery connects to the checked IP with SNI/cert for the host name (no second lookup, SF-011); redirects not followed | ✅ mitigated |
| N7 | Spoofing | Forged `From:` in support mail injects messages into another user's ticket or opens a ticket linked to the victim's account | a sender counts as verified only through the `Authentication-Results` header of our own mailbox host (`SUPPORT_AUTHSERV_ID`: DMARC or aligned DKIM pass) and when Reply-To equals From; unverified mail opens a ticket without an account and can't continue a verified one; auto-replies ignored | ✅ **SF-019** fixed |
| N8 | Tampering / DoS | Malicious import file (CSV/JSON) | size limit (`parser.MAX_BYTES`), app-wide body size and JSON depth limits (SF-010), preview before commit, quotas, idempotency | ✅ SR-07, SR-15 |
| N9 | Tampering | Object-storage URLs reused for other keys or operations | signed per key + operation, expiring (`storage/gridfs_backend`, `storage/avatars.py`) | ✅ SR-15 re-checks |
| N10 | Info disclosure | AI coach leaks another user's data or a prompt-injected template | in-house rules engine only, per-user context, moderation, cache keyed by user (`ai/`) | ✅ for the rules engine; re-model before any hosted LLM (SR-11) |
| N11 | Elevation | Client-side flag values trusted for entitlements | entitlements computed server-side (`rbac/service.py`); flags are UX only | SR-10 |
| N12 | Repudiation / Spoofing | Session ended from the sessions list or by a password change keeps devices/streams | ended sessions drop devices and close their streams like logout | ✅ **SF-002** fixed |
| N13 | DoS | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| N14 | Spoofing | Dormant Facebook login without the pre-hijacking defence | endpoint and config keys removed | ✅ **SF-004** fixed |
| N15 | Repudiation / Elevation | Attacker with a fresh session turns MFA off or adds a passkey; the owner isn't told by email | every factor change is emailed to the account address (`auth/security_alerts.factor_changed`, no opt-out), next to the in-app `security.alert`; password/email changes and new devices are emailed too | ✅ **SF-007** fixed |
| N16 | Info disclosure | Any signed-in user checks which emails have accounts via `PATCH /users/<id>` (`EMAIL_TAKEN` before re-auth, no rate limit) | re-auth before the lookup; 3 email-change attempts per account per hour (SF-008, SF-014) | ✅ mitigated |
| N17 | Tampering / DoS / Info disclosure | Public web-vitals beacon `POST /api/v1/telemetry/vitals` (OB-22): fake beacons skew the numbers, inject labels or explode series; the beacon tracks visitors | closed lists for `metric` and `route_group` (unknown → 400, nothing observed), no extra keys, numbers only and clamped, body ≤ 1 KB, `application/json` only (cross-site sends need a CORS preflight that only the SPA origins pass), 30/min per IP (`telemetry_vitals`); refusals counted by reason; no cookie, token, user id, IP or path read, stored or logged; the SPA sends only with analytics consent, sampled (`controller/telemetry_controller.py`, `test_web_vitals.py`). No state and no cookie, so no CSRF token | ✅ OB-22; a slow skew from many IPs stays possible (accepted: the numbers are an operational hint, never a decision about a person) |
| N18 | Spoofing / Info disclosure / Elevation | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| N19 | Spoofing / Info disclosure / Tampering | _withheld: open item_ | _withheld: open item_ | 🟨 |

## 5. Privacy threats (LINDDUN)

| # | LINDDUN | Data flow | Threat | Controls | Status / review |
|---|---------|-----------|--------|----------|-----------------|
| P1 | Linkability | analytics events | events linked back to a user across salt periods | pseudonymous actor = HMAC(user, rotating salt); salts expire; 13-month TTL; withdrawing consent unlinks the user's past events | ✅ SR-22, **SF-037** fixed |
| P2 | Identifiability | match cards, chat | rare value + city + age band identify a person | per-pair aliases, k-anonymity, coarse city/age (S1) | SR-12 |
| P3 | Identifiability | logs | raw user ids, IPs, UA and URL tokens in gunicorn/nginx logs | the app log is pseudonymous; proxy and SPA logs mask ids and URL tokens and leave out query string, Referer and User-Agent; no gunicorn access log. The client IP stays in the proxy log for incident response, up to 30 days (`docs/privacy/retention.md`) | ✅ **SF-001**, **SF-047** fixed |
| P4 | Non-repudiation (as privacy harm) | chat, reports | a user can't deny sensitive content they wrote | chat encrypted at rest, purged 90 days after the contact ends; staff see only reported snapshots | SR-12 / SR-21 |
| P5 | Detectability | _withheld: accepted risk_ | _withheld: accepted risk_ | _withheld: accepted risk_ | 🟨 accepted |
| P6 | Disclosure | values, goals, notes, reports (special-category risk) | exposure via IDOR, exports, webhooks, calendar feed, backups | owner checks on every `/users/<id>` route; export rate-limited; user-chosen webhooks/feeds; backups encrypted (runbook) | SR-06 / SR-15 / SR-16 |
| P7 | Disclosure | support tickets | staff read free text that may contain special-category data | admin-only, audited; tickets without an account are deleted 1 year after the last message | ✅ **SF-036** fixed |
| P8 | Unawareness | AI coach, matching, analytics | users don't know what is inferred (derived top values, match scores) | consents (`auth/consents.py`), AI opt-in, matching consent; in-app statements checked true (SR-23); privacy policy, terms and cookie notice in the app (en/es/ru) | ✅ **SF-039** fixed; a lawyer's review is pending (E-13.01, E-13.02) |
| P9 | Non-compliance | _withheld: open item_ | _withheld: open item_ | _withheld: open item_ | 🟨 |
| P10 | Linkability / Non-compliance | landing page | Google Maps embed sends every visitor's IP/UA to Google before consent | the map loads only with consent to external media | ✅ **SF-038** fixed |

## 6. Top-10 abuse cases and the reviews that must cover them

| Rank | Abuse case | Likelihood × impact | Review(s) |
|------|-----------|---------------------|-----------|
| 1 | IDOR on any `/users/<id>` or social object (read someone's values/goals/notes/chat) | M × H | SR-06, SR-12, SR-24 |
| 2 | Account takeover via credential stuffing or phished password, then email/MFA change | M × H | SR-04 (✅ controls verified), SR-05 |
| 3 | Staff account takeover → bulk read of tickets, metrics, roles change | L × H | SR-06, SR-20 |
| 4 | SSRF via webhooks into internal services or cloud metadata | M × H | SR-07, SR-19 |
| 5 | Stored XSS in user content (titles, bio, chat, support replies, What's new) stealing in-memory tokens | L × H | SR-07, SR-09 |
| 6 | De-anonymising match cards / harassment through invites and chat | M × M | SR-12, SR-10 |
| 7 | Leak of logs/backups containing raw ids, URL credentials or special-category data | L × H | SF-001, SR-16, SR-20 |
| 8 | Spoofed inbound support mail used to social-engineer staff or inject into tickets | M × M | SR-14 |
| 9 | Malicious import/export files (CSV injection, oversize, zip) | M × M | SR-15 |
| 10 | Supply-chain compromise of a dependency or base image | L × H | SR-03 (✅ baseline), SR-18 |

## 7. Assumptions to confirm (SR-19 and others)

1. The docker-compose network is not reachable from the internet; only the proxy (TLS) and web ports are published.
2. Mongo and Redis require credentials in every non-dev deployment (enforced at start-up, B-028) and aren't published on host ports (the local `docker-compose.yml` publishes Mongo, Redis, MinIO, Grafana, Prometheus, API and events on all interfaces: fine for a dev machine, not for a server → SR-19).
3. `TRUST_PROXY` is on only behind exactly one proxy that overwrites `X-Forwarded-For` (rate limits and admin IP allowlist depend on it).
4. The support mailbox host adds an `Authentication-Results` header, and `SUPPORT_AUTHSERV_ID` is set to its id (N7; unset means no sender is verified).
5. Container logs are rotated at ≤ 30 days and readable only by operators (SF-001).
6. Backups are encrypted with a passphrase kept outside the backup host (`docs/runbooks/backup-restore.md`).
7. No hosted AI provider is enabled; it needs this model updated first. Browser push (I-11.15) is built and off until
   `VAPID_PRIVATE_KEY` is set. Its endpoints come from clients: only four known push-service host families over HTTPS
   on port 443 are called, without redirects (SSRF); the endpoint is a capability URL, so it isn't logged, returned or
   exported; the text is end-to-end encrypted to the browser (RFC 8291); a subscription goes with its session. Stripe billing is built and
   modelled (section 3) but off in the beta: switching it on needs the privacy policy version that names Stripe
   live first.
