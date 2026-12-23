# I-01.14 · CSV/XLSX export and import for translators

| Field | Value |
|-------|-------|
| **ID** | I-01.14 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.13 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 Translation workflow |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `npm run i18n:export -- --lang ru` writes one CSV (no XLSX: spreadsheets open UTF-8 CSV with BOM) (key, EN, current translation, max length hint)
- [x] 2. `npm run i18n:import` validates placeholders and writes back to `locales/<lang>/*.json`
- [x] 3. Round-trip test (export → import → no diff)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `scripts/i18n-transfer.mjs`: `exportCsv(lang)` → columns namespace, key, en, translation, max_length (≈ +40 %, +30 % for `_short`); `importCsv(lang, csv)` writes `src/locales/<lang>/<ns>.json` in English key order, skips empty translations, rejects unknown keys and placeholder mismatches (`{{x}}` and `<Trans>` `<0>` tags) with line numbers; CLI exits 1 on rejects. npm: `i18n:export`, `i18n:import`. `i18n-*.csv` is git-ignored.
- Tests: `src/__tests__/i18n/i18nTransfer.test.js` (round trip, rejects, CSV quoting).

## Value

Translators who don't use git can work in a spreadsheet, and their work comes back into the repo without manual copy-paste.

## Acceptance criteria

- [x] Import rejects rows with mismatched placeholders and reports them

