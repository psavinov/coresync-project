# SR-01 · Scope, asset inventory and personal-data map

| Field | Value |
|-------|-------|
| **ID** | SR-01 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P0 · Prep & baseline |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Standards** | ASVS V15.1 (architecture docs), GDPR Art. 30 |
| **Related tasks** | I-13.14, plan 13 §13.2 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. Route inventory generated from the live `url_map` (script in the session scratchpad; re-run by
  iterating `app.url_map` with `inspect.unwrap` on each view). Data map built from models, erasure registry and compose.

## Objective

Know exactly what we protect before judging how: every component, entry point, data store, third party and personal-data field, with its sensitivity.

## Scope

**In:**

- All services (API, events/SSE, workers, SPA, nginx, local proxy), data stores (Mongo, Redis, object storage), email/push, AI provider, Stripe, Google
- Every collection and field holding personal data, classified: identity · contact · special-category (values/goals can reveal health, religion, sexuality, family) · behavioural · financial · security
- Entry points: public routes, authenticated routes, admin routes, webhooks, inbound email, SSE, jobs, CLI/scripts

**Out:** Remediation work (goes to findings)

## Review checklist

- [x] List components and trust boundaries (browser ↔ nginx ↔ API ↔ stores ↔ third parties) → `inventory/data-map.md` (diagram + 8 boundaries)
- [x] Enumerate every HTTP route (method, auth requirement, role) into a route inventory table → `inventory/routes.md` (211 method+path pairs: 120 user, 54 staff, 35 public, 2 refresh-cookie)
- [x] Enumerate collections/keys and classify each personal-data field; mark special-category and free-text fields → data map table (≈45 collections + object storage, Redis, logs)
- [x] Map data flows to third parties (what fields leave, where, legal basis, region) → data map "Data leaving our hosts" (Google, dormant Facebook, SMTP, optional S3, user webhooks, calendar clients; no AI provider, push sender or Stripe exists yet)
- [x] List privileged actors: admin, moderator, support, ops, CI → data map "Privileged actors"
- [x] Compare with RoPA (`docs/compliance/`) and the threat model: note anything missing in either → RoPA not written yet (E-13.05, ⬜, already tracked); threat model missed every feature shipped → refreshed in SR-02; logs and Facebook missing from both → SF-001, SF-004
- [x] Agree severity scale, rules of engagement and out-of-scope items (see README) → README scale used as is; tests only on the local stack and in-process test client; no production access

## Method & tools

route listing from the app router, Mongo `listCollections` + sample schema, `docker compose config`, grep for outbound HTTP clients

## Outputs

- [`inventory/routes.md`](inventory/routes.md) (route inventory)
- [`inventory/data-map.md`](inventory/data-map.md) (field classification + flows)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-001](Findings/SF-001-access-logs-raw-paths-url-tokens.md) | Gunicorn/proxy access logs keep raw paths with user ids and URL credentials | Medium | ⬜ Open |
| [SF-004](Findings/SF-004-dormant-facebook-login-parity.md) | Dormant Facebook login lacks Google's protections; not in data map/threat model | Low | ⬜ Open |

## Summary

**Covered:** all API/events routes (from the running app, not docs), every Mongo collection referenced in code, object
storage, Redis, logs, outbound HTTP clients, privileged actors.

**Solid:** every `/users/<user_id>/…` route goes through `token_required`/`requires_recent_auth` (path id must equal
token `sub`); every `/api/v1/admin/*` route through `admin_required` (MFA + recent login + audit). Every public
state-changing route except unsubscribe is rate-limited. No third party receives user content by default: the AI coach
is an in-house rules engine, push and billing aren't built.

**Gaps:** raw access logs are an undocumented personal-data store with credentials (SF-001); a dormant Facebook login
is an unlisted third party (SF-004); RoPA not written yet (E-13.05); orphan support tickets and `audit_log` have no
retention limit (input for SR-21).

**Uncertain:** production hosting (log shipping, backups location, S3 region) isn't in the repo: confirm in SR-19/SR-22.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
