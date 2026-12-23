# I-01.13 · i18n quality tooling: key parity, extraction, lint rule

| Field | Value |
|-------|-------|
| **ID** | I-01.13 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.02 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3, §1.6 acceptance |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. (Own extractor instead of `i18next-parser`, no new dependency) `npm run i18n:extract` reports keys used in code but missing from `en`
- [x] 2. `npm run i18n:check`: identical key sets and identical `{{placeholders}}` across locales; lists unused keys
- [x] 3. Vitest test that runs the parity check
- [x] 4. Enable `eslint-plugin-i18next` `no-literal-string` in JSX with an allow-list
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `scripts/i18n-check.mjs` (`npm run i18n:check`, alias `i18n:extract`): keys used in code (`t/tc/tCanvas/tAuth('…')` with the file's `useTranslation(ns)` aliases, `i18n.t('ns:…')`, `<Trans i18nKey>`, `labelKey`) missing from `en` → error; per-locale key parity (plural suffixes folded) and `{{placeholder}}` parity → error; unused `en` keys → warning (24 today: planned report statuses, language names, spare short forms). Dynamic keys (t(`theme.`)) keep their prefix alive. Chose a small script over `i18next-parser` (no extra dependency, knows our alias names).
- `src/__tests__/i18n/i18nTooling.test.js` runs the checks in `npm test` with controls (missing RU key, renamed placeholder, plural forms, missing file, unknown key).
- ESLint: `eslint-plugin-i18next` `no-literal-string` (mode `jsx-only`, text props label/placeholder/aria-label/title/alt/…; callee allow-list for our `t` aliases and form helpers; IconPreview exempt). Contact details moved to a `CONTACT` constant; the pre-i18n `LoadingScreen` has a documented disable. Note: the rule only inspects JSX inside function components.
- Lint test in `designLint.test.js`.

## Value

Missing or broken translations are caught automatically on every local check, so no language silently falls back to English.

## Acceptance criteria

- [x] A missing RU key or a renamed placeholder fails `npm test`
- [x] Lint fails on a new hard-coded JSX string

