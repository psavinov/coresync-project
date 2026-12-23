# I-01.06 · Sync language with the account across devices

| Field | Value |
|-------|-------|
| **ID** | I-01.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.04, I-01.05 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. On login/session restore, apply `user.language` and write it to localStorage
- [x] 2. When logged in, changing the selector PATCHes `language` (debounced, error toast on failure)
- [x] 3. Send the visitor's local choice with sign-up
- [x] 4. API client sends `Accept-Language` with the active language
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `components/LanguageSync.js` `useLanguageSync()` (used by LanguageSelector): account `language` applied on login / restore via `setLanguage` (also stored locally); a signed-in change PATCHes `{language}` after 500 ms (`LANGUAGE_PATCH_DEBOUNCE_MS`), error → toast (`common:language.save_failed`) and the local choice stays.
- Sign-up sends `language: activeLanguage()`; `util/api/client.js` sends `Accept-Language` on every request. `activeLanguage()` lives in `src/i18n.js`.
- Tests: `src/__tests__/i18n/languageSync.test.js`.

## Value

A user who chooses Russian on their laptop sees Russian on their phone after logging in.

## Acceptance criteria

- [x] Account value wins on login; local value is used before login
- [x] Vitest covers login override and PATCH on change

