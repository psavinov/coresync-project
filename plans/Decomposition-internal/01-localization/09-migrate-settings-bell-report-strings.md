# I-01.09 · Move settings, notifications bell and report screens to `t()`

| Field | Value |
|-------|-------|
| **ID** | I-01.09 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Replace literals in Settings, notifications bell popover and ReportDisplay
- [x] 2. Move motivational quote lookups to a locale-aware loader (content comes in I-01.17)
- [x] 3. Update tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `t()` in Settings (all tabs; gender option keys `social.gender_options.*`, the API value `preferNotToSay` unchanged), PrivacySettings, AccountSecurity (device "{{browser}} on {{os}}", "Last active {{date}}"), ReportDisplay (titles/bodies from `report:insight.*` with the §1.2 copy, overview explanations, pills via `canvas:target.*_short`). The bell popover was done in I-01.07.
- Quotes: `src/util/useQuote.js` loads `locales/<lang>/quotes.json` lazily (EN fallback), picks once per mount, re-picks on language change; ValuesDisplay / GoalsDisplay / ActionsDisplay use it. The old `util/constants/popular*Quotes.js` files are now unused by components (only `utils.test.js` still imports them) — delete them in I-01.17.
- Report fetch and the sessions list depend on `t` (they reload on a language change).
- Report v2 texts remain I-02.14.

## Value

Settings and daily reminders are understandable in every language; the current report is translatable until report v2 replaces it.

## Scope

**Out (other tasks):**

- Report v2 insight texts (I-02.14)

## Acceptance criteria

- [x] No literal strings remain in these components

