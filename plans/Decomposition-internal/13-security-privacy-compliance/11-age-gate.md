# I-13.11 · Age gate (16+ app, 18+ social)

| Field | Value |
|-------|-------|
| **ID** | I-13.11 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Date of birth required at sign-up; < 16 blocked with a kind message
- [x] 2. 18+ check feeds social eligibility
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/age.py` (`age_on`, `may_use_app` 16+, `may_use_social` 18+; birthdays count from their own date, Feb 29 from Mar 1). `POST /users` (password and Google): `DOB_REQUIRED`, `AGE_RESTRICTED` (kind message, `params.min_age`, also for future dates), invalid → `VALIDATION_ERROR`. `PATCH /users/<id>/profile` refuses `discoverable` without an 18+ DOB on file (403 `SOCIAL_AGE_RESTRICTED`, after the consent validation).
- FE Signup: the DOB is a required native `<input type=date autocomplete=bday>` (replaces the popover picker there), client-side DOB and 16+ checks; copy in EN errors.json / auth.json, codes in `docs/api/error-codes.md`.
- Legal review of the wording is still open (plans/13 row 1). Existing users without a DOB keep access; they need one before enabling Community.
- Tests: `backend/test/test_age_gate.py`, FE auth-forms tests.

## Value

Complies with EU/Spanish consent age rules and keeps minors out of social features.

## Acceptance criteria

- [x] Tests for boundary dates

