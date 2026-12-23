# I-15.13 · Outgoing webhooks (later, Premium)

| Field | Value |
|-------|-------|
| **ID** | I-15.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 3 d |
| **Depends on** | I-12.08, I-07.06 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Per-user endpoints; events action completed / goal achieved / report ready
- [x] 2. HMAC signatures, retries, delivery log
- [x] 3. Premium entitlement
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/webhooks/`: endpoints CRUD + secret rotation + `ping` test + delivery log + redeliver (`/users/<id>/webhooks…`, ≤5 per user); events `action.completed` (check-in done; once per action/day), `goal.achieved` (once per goal), `report.ready` (every snapshot) emitted from action_log/goal controllers and `report/store.create_snapshot`. HMAC-SHA256 `CoreSync-Signature: t=…,v1=…` over `"<t>.<body>"`; secrets `whsec_…` shown once, stored with field_crypto (`WEBHOOK_ENCRYPTION_KEY`, default from SECRET_KEY). Delivery log `webhook_deliveries` (30-day TTL, attempts with code/error/duration/response excerpt); retries 1m/5m/30m/2h/6h/24h; 410 or 10 failed deliveries in a row disable the endpoint. SSRF guard: https only (http only with `WEBHOOKS_ALLOW_HTTP` in DEV_MODE), no credentials, public addresses only, re-checked before every attempt, no redirects. Jobs `deliver_webhook` + `sweep_webhook_deliveries` (every minute; covers no-Redis setups).
- Premium: feature `integrations.webhooks` (seed: premium on), checked on create/enable/test/redeliver/rotate and at emit time. Migration 0055 (indexes + seed). In OWNED_BY_USER_ID; export strips `secret`.
- Tests `test_webhooks.py` (21), incl. an independent check of the documented signature algorithm. Docs `docs/api/webhooks.md` (Python + Node verifiers), rbac.md, CHANGELOG, `.env.example`. `schema.d.ts` regenerated. No Settings UI yet (API only).

## Value

Power users automate ("when I complete X, log it in Notion") via signed webhooks.

## Acceptance criteria

- [x] Signature verifiable with documented algorithm

