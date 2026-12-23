# I-01.18 · Pseudo-locale `en-XA` for development

| Field | Value |
|-------|-------|
| **ID** | I-01.18 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Generate `en-XA` at dev time from `en` (brackets, accents, +40 % padding)
- [x] 2. Expose it in the selector only in dev mode
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/i18n-dev/pseudo.js` (`pseudoLocalize`, `pseudoBundle`): accents, `[ … ~~]` brackets, ≈ +40 % padding; `{{placeholders}}`, `<0>` and `<strong>` tags kept. `src/i18n.js`: `PSEUDO_ENABLED` (dev server only, not tests), `SELECTABLE_LANGUAGES`; `loadNamespace('en-XA')` lazily imports the pseudo module and converts the EN bundle; the stored choice survives reload in dev.
- Selector lists "Pseudo (en-XA, dev)" only in dev. `scripts/check-no-pseudo.mjs` runs in `postbuild` and fails if pseudo code reaches `build/assets`.
- Tests: `src/__tests__/i18n/pseudoLocale.test.js`. Next: I-01.19 walks every screen in en-XA at 375 px (needs a browser).

## Value

Developers immediately see hard-coded text and truncation problems by switching to an accented, 40 % longer fake language.

## Acceptance criteria

- [x] `[Ŝàvé ~~~~]`-style strings visible in dev; never shipped in production builds (post-build guard)

