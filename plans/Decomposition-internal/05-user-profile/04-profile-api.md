# I-05.04 · Profile API (GET/PATCH)

| Field | Value |
|-------|-------|
| **ID** | I-05.04 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-05.02 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET/PATCH /users/{id}/profile` with validation, handle uniqueness, reserved words, 1 change per 30 days
- [x] 2. Tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/controller/profile_controller.py`: `GET /users/<id>/profile` (creates a missing profile, returns `self_view`), `PATCH` (rate-limited 30/min) with `ProfilePatch` (extra=forbid: `derived`, consent, handle bookkeeping not writable; nested `social`/`notify` merge), merged doc validated by `Profile` (so discoverable still needs consent).
- Handles: taken → 409 `HANDLE_TAKEN` (also on a race via the unique index); reserved / malformed → 400 `VALIDATION_ERROR`; a non-case change within 30 days → 429 `HANDLE_CHANGE_TOO_SOON` with `retry_after`; the first change from the provisional handle is free (`handle_changed_at` unset). Codes in `docs/api/error-codes.md` and EN errors.json (RU/ES with I-01.15/16).
- Tests: `backend/test/test_profile_api.py`. Settings UI (I-05.13+) not built yet.

## Value

Users can set their display name, handle, bio and pronouns.

## Acceptance criteria

- [x] Handle conflict → 409 with code

