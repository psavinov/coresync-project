# BI-004 · Some user-facing error codes fell back to English text

| Field | Value |
|-------|-------|
| **ID** | BI-004 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | Frontend · i18n |
| **Found in** | BR-05 |
| **Related tasks** | BR-05, BR-07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Gap

`IDEMPOTENCY_IN_PROGRESS`, `IDEMPOTENCY_KEY_REUSED`, `IDEMPOTENCY_KEY_INVALID`, `INVALID_CURSOR` and `PLACES_NOT_IMPORTED` had no catalogue entry, so es/ru users saw the server's English message.

## Proposal

Done: messages in en/es/ru, plus `__tests__/i18n/errorCodes.test.js`, which scans the backend for `error(..., code=...)` and fails on any user-facing code without a translation (staff- and API-only codes listed with the reason). 0.1 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Test guards new codes
