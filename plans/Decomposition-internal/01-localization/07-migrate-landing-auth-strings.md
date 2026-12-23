# I-01.07 · Move landing, header and auth screens to `t()`

| Field | Value |
|-------|-------|
| **ID** | I-01.07 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3–1.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Replace literals in `Main`, `About`, `Contact`, `Header`, `ProfileBar`, `Login`, `Signup` with `t()` keys
- [x] 2. Localize `index.html` title/description and the PWA manifest name (build-time per default locale + runtime title)
- [x] 3. Update component tests to render with an i18n test provider
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `t()` in Main, About (new 3-paragraph copy), Contact, Header (nav, log-in/sign-up, bell, notifications popover + stop confirm, menu toggle), ProfileBar, Login, Signup, plus ThemeSwitcher, BottomTabBar, AddFab, header app nav (`navItems` now carry `labelKey`) and page titles. Dialog close buttons pass `closeLabel`.
- The visible EN copy changed to the I-01.02 catalogue (e.g. "Log in", "Sign up", "Log in to CoreSync", "Create your account", "Get started", "Keep improving", "Add sub-goal" on the FAB); tests updated accordingly.
- `index.html` description + manifest name use the new EN copy (build-time default); at runtime `<meta name=description>` follows the language (`common:app.description`, in `src/i18n.js`).
- No separate i18n test provider was needed: tests load the EN catalogues synchronously (I-01.03). RU smoke: `src/__tests__/i18n/landingAuthRu.test.js` (fake "[ru]"-marked catalogue). Inventory ticks in `docs/i18n/en-inventory.md`.
- Not in scope here: the forgot-password form inside Login and EmailVerification / ReConsent banners (PasswordReset & co.) — pick them up with I-01.09 or a follow-up.
- Follow-up: forgot/reset password, email verification, re-consent, 404, RequireAuth, honeypot, password strength and API client messages now use `t()` too; every file in `docs/i18n/en-inventory.md` is ticked.

## Value

The first screens a visitor sees (landing, About, Contact, header, log-in, sign-up) work in all three languages.

## Acceptance criteria

- [x] No hard-coded user-visible strings remain in these components
- [x] Tests pass in EN and with a RU smoke render (`landingAuthRu.test.js` marks every EN string and fails on any unmarked text)

