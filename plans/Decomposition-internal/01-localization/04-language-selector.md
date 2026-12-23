# I-01.04 · Language selector in the header

| Field | Value |
|-------|-------|
| **ID** | I-01.04 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Build `LanguageSelector` (react-bootstrap Dropdown, globe icon + ISO code, options in their own language with `lang` attributes)
- [x] 2. Place it in `Header` before the auth/profile controls; inside the burger menu at the top on mobile
- [x] 3. Persist to `localStorage['coresync.lang']`; add aria-label `Language: English` and keyboard tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `components/LanguageSelector.js` (react-bootstrap Dropdown like ThemeSwitcher): globe + ISO code, `aria-label` "Language: English" (`common:language.label`), `menuitemradio` options English · Русский · Español with `lang` attributes (`LANGUAGE_NAMES`, never translated), `setLanguage()` → localStorage + `<html lang>`. Optional `onChange(lang)` for I-01.06 (PATCH the profile).
- Header: first `<li>` in the nav (top of the mobile sheet); CSS `order` shows it after the page links and before theme + log-in on desktop. 44 px target.
- Current language uses `i18n.language`, not `resolvedLanguage` (that stays "en" while RU/ES files are missing).
- Tests: `src/__tests__/i18n/languageSelector.test.js`.

## Value

Users can pick English, Русский or Español from any screen, including on mobile, and the choice survives a reload.

## Acceptance criteria

- [x] Selector is keyboard-operable and announced correctly by a screen reader (keyboard test; real screen-reader pass still open)
- [x] No flags are used; option labels are English · Русский · Español
- [x] Choice persists across reloads for anonymous visitors

