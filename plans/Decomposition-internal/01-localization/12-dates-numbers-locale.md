# I-01.12 · Locale-aware dates, numbers and week start

| Field | Value |
|-------|-------|
| **ID** | I-01.12 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 Dates |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `src/util/dates.js` takes the date-fns locale from i18n (`enUS`, `ru`, `es`)
- [x] 2. Pass the locale and `weekStartsOn` to react-day-picker
- [x] 3. Format scores/percentages with `Intl.NumberFormat(lang)`
- [x] 4. Unit tests per locale
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/dates.js`: `DATE_LOCALES` (date-fns `enUS`, `ru`, `es`), `dateLocale()`, `weekStartsOn()`; `formatDisplayDate/DateTime` use the active language (05/10/2024 · 10.05.2024 · 10/05/2024). API formats (`toApiDate*`, `formatIsoDay`) are unchanged. `DatePickerPopover` passes `locale` + `weekStartsOn` (Monday for RU/ES).
- `util/numbers.js`: `formatNumber(value, options)` and `formatPercent(ratio)` via `Intl.NumberFormat(lang)`; report scores use it. Sessions "Last active" now shows the localized date.
- Signup/Settings date-of-birth inputs still show `yyyy-MM-dd` (unambiguous); I-04.19 reworks those inputs.
- Tests: `src/__tests__/i18n/datesNumbers.test.js`.

## Value

Dates and numbers look native (10.05.2024 in Russian, 0,5 in Spanish) and the calendar starts on Monday where expected.

## Acceptance criteria

- [x] `format(date,'P')` output matches the examples in §1.3 for each locale

