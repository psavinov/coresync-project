# B-034 · Raw translation keys shown ("mfa.code", "network") when a screen reads a namespace it doesn't load

| Field | Value |
|-------|-------|
| **ID** | B-034 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · i18n (`src/i18n.js`, `components/Login.js`, `profile/SocialPrivacySettings.js`, `util/api` errors) |
| **Found in** | login → MFA step; any API error message; Community privacy focus areas |
| **Related tasks** | I-01.03, I-01.06, I-13.04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced in Chromium (`vite preview`, login answer mocked as MFA required): the MFA step read `mfa.login_title | mfa.login_body | mfa.code | mfa.use_recovery`; a failed request showed `network`.
- Cause: namespaces load lazily (`resourcesToBackend`), and Suspense waits only for the namespaces a component's `useTranslation()` lists. Login listed `auth` but read `mfa.*` with `{ ns: 'settings' }`, so it worked only if another screen (Settings) had loaded `settings` earlier: hence "sometimes". API error messages use the global `i18n.t('errors:…')` outside any component; only `UpgradePrompt` ever loaded `errors`. The new guard found a third case: `SocialPrivacySettings` read `canvas:category.*` with only `settings` loaded.
- Unit tests missed all of it: in test mode every catalogue is bundled up front.
- Fix: Login `useTranslation(['auth', 'settings'])`; SocialPrivacySettings `['settings', 'canvas']`; `errors` preloaded with `common` at start-up (`PRELOADED_NAMESPACES`, ~2 kB gzip, its own chunk).
- Verified in Chromium: MFA step fully translated; failed request shows "We can't reach CoreSync…".
- Regression: `src/__tests__/i18n/namespaceLoading.test.js`, a static check over `src/` that every namespace read via `{ ns }` / `t('ns:…')` is in the file's `useTranslation()` lists or preloaded, and every global `i18n.t('ns:…')` namespace is preloaded (fails on the old code, with controls).

## Description

Some texts appear as raw keys instead of translations, on some visits but not others.

## Steps to reproduce

1. Fresh page load (no Settings opened). Log in to an account with two-step verification.
2. Or: trigger any API error (e.g. offline) on a screen that never loaded `errors`.

## Expected

Translated texts.

## Actual

`mfa.login_title`, `mfa.code`, `mfa.use_recovery`; `network` instead of the connection error message.

## Analysis

See resume notes.

## Acceptance criteria

- [x] MFA step translated on a fresh load.
- [x] API error messages translated on any screen.
- [x] Static regression check for cross-namespace reads.
