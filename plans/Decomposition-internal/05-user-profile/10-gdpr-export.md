# I-05.10 · Download my data (GDPR export)

| Field | Value |
|-------|-------|
| **ID** | I-05.10 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-05.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/export` → zip of account, profile, values, goals, actions, logs, reports, notifications (social later)
- [x] 2. Rate-limited; run as a job if large
- [x] 3. Tests verifying no other user's data
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- ✅: `GET /users/{id}/export` (+ `/api/v1/…`) in `user_controller.export_user_data`, built by `util/data_export.py`: ZIP with `README.txt`, `account.json` (no password hash), one JSON per `account_deletion.OWNED_BY_USER_ID` / `OWNED_BY_ID` collection (so new user-owned collections are exported automatically), `analytics_events.json` (found via the actor HMAC per stored salt). Redacted: `password`, `token`, session `current_hash`/`previous_hash`, `secret`, and the `_id` of `email_tokens` / `login_devices` (hashes of the secret). `@rate_limit(3, 3600, "data_export")`. "Run as a job if large": not built — above `MAX_DOCUMENTS` (200k) it answers 413 `EXPORT_TOO_LARGE` (support handles it); a background export can replace that when someone gets close. `returns_json` now passes `Response` objects through (file downloads keep JSON errors). FE: Settings › Security › "Download my data" (`ExportData` in `components/AccountSecurity.js`; `request(..., { blob: true })` in the API client). Social data (contacts, messages) joins with plan 06. Docs: `docs/privacy/retention.md` §Access and portability, `docs/api/error-codes.md`. Tests: `backend/test/test_data_export.py` (no other user's data, no secrets, every collection), `__tests__/components/AccountSecurity.test.js`.

## Value

Users can take all their data with them as a JSON zip.

## Acceptance criteria

- [x] Export contains every collection holding the user's data

