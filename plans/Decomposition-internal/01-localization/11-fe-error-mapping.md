# I-01.11 · Frontend: translate API errors by code

| Field | Value |
|-------|-------|
| **ID** | I-01.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.10, I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `errors.json` keys per code and validation templates (`errors.validation.range`, …)
- [x] 2. Central `toUserMessage(err)` in the API client: `errors.<CODE>` → fallback to `message`
- [x] 3. Render field errors next to their inputs
- [x] 4. Vitest for mapping, fallback and validation templates
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/util/api/errorMessages.js`: `toUserMessage(data, fallback)` (`errors:<CODE>` if the catalogue has it → server `message` → fallback → generic), `fieldMessage({field, rule, params})` from `errors:validation.<rule>` with `errors:field.<name>`, `fieldErrors(data)`. `request()` uses it, so every existing `error.message` in the UI is already translated; `ApiError` gains `code` and `fields`.
- EN `errors.json` has a text per code (I-01.10), `validation.*` templates and `field.*` names.
- Value and goal editors: a server VALIDATION_ERROR puts `title` / `weight` messages under their inputs (`aria-invalid`, described-by, in the summary); cleared when the user edits. Other errors still go to the alert.
- Tests: `src/__tests__/i18n/errorMapping.test.js`.

## Value

Users see a clear message in their language for every API error, including field-level validation messages.

## Acceptance criteria

- [x] Unknown codes fall back to the server message
- [x] "Importance must be between 1 and 5" is rendered from the template in all locales (tested with a RU template; real RU/ES texts come with I-01.15/16)

