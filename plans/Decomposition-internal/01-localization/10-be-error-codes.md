# I-01.10 · Backend: stable error `code` on every error response

| Field | Value |
|-------|-------|
| **ID** | I-01.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 Backend messages |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Define an error-code enum (`EMAIL_TAKEN`, `CAPTCHA_FAILED`, `SERVER_ERROR`, `VALIDATION_ERROR`, …) in `util/http.py`
- [x] 2. Return `{code, message, error}` from all controllers; split the shared "Something went wrong" into specific codes
- [x] 3. Map Pydantic errors to `code: VALIDATION_ERROR` + `fields: [{field, rule, params}]`
- [x] 4. Tests asserting the code for each known error path
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/http.py`: `error(status, message, name=None, code=None, **extra)` always emits `code` (call-site code, else `STATUS_CODES` by status); `not_found()` adds `params.entity`; `validation_fields(exc)` → `[{field, rule, params}]` (`range` with both bounds for importance). App handlers: HTTP errors by status, pydantic → `VALIDATION_ERROR` + `fields`, unexpected → `SERVER_ERROR`. Password problems → `PASSWORD_TOO_SHORT/TOO_LONG/BREACHED/TOO_WEAK` (`util/passwords.problem_code`). ~45 call sites carry specific codes; the analytics `event.*`/`batch.*` codes now go through `error()` too.
- Reference: `docs/api/error-codes.md`. EN texts for every code in `frontend/coresync/src/locales/en/errors.json` (used by I-01.11).
- Tests: `backend/test/test_error_codes.py`.
- Not specific yet: the consent "unknown kind" f-string (gets `BAD_REQUEST`).

## Value

The frontend can show precise, translated error messages ("This email is already registered") instead of one generic English sentence.

## Acceptance criteria

- [x] Every 4xx/5xx JSON response has a `code`
- [x] Validation errors list field, rule and params (e.g. `range`, `{min:1,max:5}`)

