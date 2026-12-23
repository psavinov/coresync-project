# I-01.05 · Backend: `users.language` field

| Field | Value |
|-------|-------|
| **ID** | I-01.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `language: Literal['en','ru','es'] = 'en'` to `User` and `UserUpdate` (non-nullable), and to sign-up fields
- [x] 2. Return it from login, Google login, sign-up, `/auth/refresh` and `PATCH /users/{id}`
- [x] 3. Tests: default, accepted values, unknown value → 400 `VALIDATION_ERROR`, partial PATCH
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `Language = Literal['en','ru','es']` in `db/model/types.py`; `User.language` (default 'en', so existing users need no migration), `UserUpdate.language` (non-nullable), accepted at sign-up (SIGNUP_FIELDS). Returned in login/refresh/sign-up/PATCH payloads via User.to_json().
- Tests: `backend/test/test_user_language.py`.

## Value

The account remembers the user's language, which later drives emails, digests and push texts.

## Acceptance criteria

- [x] Existing users without the field read as `en`, no migration needed
- [x] Field present in all auth payloads

