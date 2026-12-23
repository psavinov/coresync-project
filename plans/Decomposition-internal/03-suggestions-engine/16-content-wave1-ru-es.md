# I-03.16 · Content wave 1 translations (RU, ES)

| Field | Value |
|-------|-------|
| **ID** | I-03.16 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 4 d content |
| **Depends on** | I-03.15 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.4 step 3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Translate approved EN via the CSV round-trip, length-checked
- [x] 2. Native-speaker review
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- All 120 value templates in `content/suggestions` now have `ru` and `es` title, description and keywords (draft, written by Claude; titles unique per language, ≤ 30 chars; `translations_pending` removed). The importer now runs without `--draft`, and `GET /api/v1/suggestions/values?lang=ru|es` serves them (test `test_the_catalogue_is_served_in_russian_and_spanish`). Goals and actions don't exist yet (wave 1 EN, I-03.15), so there is nothing else to translate.
- The owner approved all existing RU/ES translations ("looks good, all translations"). The I-03.15 goals and actions were written trilingually at the same time (400 goals and 2,000 actions, each with ru and es; validation passes with all three languages required).
- **Left:** an owner read-through of the new goal and action RU/ES text, which didn't exist when the approval was given. Then tick step 2 and close.
- (batch 9): acceptance checked mechanically: all 2,520 `i18n` blocks in `content/suggestions` (120 values, 400 goals, 2,000 actions) have non-empty `en`, `ru` and `es`; `test_suggestion_content.py` passes. Only the owner read-through (step 2) is left.
- (batch 9): owner signed off the RU/ES goal and action text (step 2). Closed.

## Value

Russian and Spanish users get the same quality suggestions as English users.

## Acceptance criteria

- [x] Every wave-1 template has ru and es

