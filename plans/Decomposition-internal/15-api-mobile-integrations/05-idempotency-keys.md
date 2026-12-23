# I-15.05 · Idempotency keys for creates

| Field | Value |
|-------|-------|
| **ID** | I-15.05 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `Idempotency-Key` header stored with response (TTL 24 h)
- [x] 2. Apply to all POST creates
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/idempotency.py`: app hooks (registered after `add_versioned_routes`) + `@idempotent` marker on creates: values, goals, actions, actions/batch, check-ins, report snapshots, social invites, social reports, support tickets. Scope user + key (`_id` = sha256, raw key not stored), fingerprint = method + path without `/api/v1` + body. Replays carry `Idempotent-Replayed: true`; 422 `IDEMPOTENCY_KEY_REUSED`, 409 `IDEMPOTENCY_IN_PROGRESS` (pending > 60 s is taken over), 400 `IDEMPOTENCY_KEY_INVALID`. Stores 2xx/4xx except 429; 3xx/429/5xx drop the record. Collection `idempotency_keys` (TTL 24 h, migration 0051), erased with the account and in the data export (body stored as text). Not on other POSTs (secrets in responses) nor chat messages (would bypass at-rest encryption).
- SPA: `request(…, { idempotent: true })` sends a key and retries once with the same key after a network failure; only the create wrappers use it (a replayed refresh would trip reuse detection). `idempotencyKey` reuses a stored key for I-15.12.
- OpenAPI lists the header + codes on the marked endpoints. CORS allows `Idempotency-Key`, exposes `Idempotent-Replayed`. Docs: `docs/api/idempotency.md`, error-codes.md. Tests: `test_idempotency.py` (12), `api.test.js` (3 new).

## Value

Flaky mobile networks no longer create duplicate goals or check-ins.

## Acceptance criteria

- [x] Retried request returns the original response

