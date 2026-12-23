# I-05.22 · "Remember me" on login

| Field | Value |
|-------|-------|
| **ID** | I-05.22 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-05.08, I-13.04, I-13.20 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 (account essentials), [`03-cookie-session-plan.md`](../../03-cookie-session-plan.md); threat model A23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. BE: optional `remember` (default `true`) on `POST /auth/login`, `/auth/google`, `/auth/passkey`; carried through the MFA step in the `mfa_token`; session stores `persistent`
- [x] 2. BE: not remembered = browser-session cookie (no `Max-Age`) + server cap `session_short_max_age_hours` (12 h, `SESSION_SHORT_MAX_AGE_HOURS`); rotation keeps the cookie kind
- [x] 3. FE: "Remember me" checkbox in the login dialog (off by default), sent with password, passkey and Google login; en/ru/es strings
- [x] 4. Tests (BE sessions/MFA/passkey/Google, FE Login), `make api-types`, docs (threat model A23, ASVS V7.3.2, API changelog, local config)
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** BE: `auth/sessions.py` (`create_session(user, remember)`, `persistent: False` on short sessions, `remember_requested` / `remember_from_body`, cookie without Max-Age when not persistent, rotation keeps the kind); `auth_controller.login` / `google`, `mfa.challenge` (`rem` claim) + `complete_login`, `passkeys.login`; config `session_short_max_age_hours` (12, `SESSION_SHORT_MAX_AGE_HOURS`, `.env.example`). Login reads the flag through a helper so the OpenAPI spec doesn't grow a required body for `/auth/login` (documented in its description instead). Native apps always get the long session. Tests: `backend/test/test_remember_me.py` (13).
- FE: `Login.js` checkbox "Remember me" (off by default, described by a hint; hidden on the MFA / forgot steps, state kept), `options` `{remember}` through `AuthContext` (`login`, `loginWithGoogle`, `loginWithPasskey`) to `loginAPICall` (JSON body next to Basic), `loginWithGoogleAPICall`, `passkeyLoginAPICall`; en/ru/es `auth:login.remember(_help)`. Tests: auth-forms, passkeys, mfa, AuthContext, api, new `passkey.api.test.js`; request snapshots updated (new `options` param). A few extra Login tests (MFA expiry, forgot step, Google fallback) keep branch coverage ≥ 85%.
- `make api-types` also picked up pending drift from RP-04/05 (404 on `report_get_focus_goals_get` / `report_simulate_report_post`).
- Docs: threat model A23, ASVS V7.1.1 / V7.3.2, API changelog (Unreleased).
- **Owner decision:** the box stays unticked by default (shared computers first; users tick it to stay logged in for 7 days).

## Value

Someone on a shared or borrowed computer can log in without staying signed in after the browser closes; on their own device they still stay signed in for 7 days.

## Design

- **Remembered** (box ticked, or any client that doesn't send `remember`, e.g. native apps and sign-up): unchanged: persistent cookie, session ends `session_max_age_hours` (168 h) after login.
- **Not remembered**: the refresh cookie has no `Max-Age`/`Expires`, so the browser drops it when it closes; the server caps the session at `session_short_max_age_hours` (12 h) anyway, because browsers that restore the previous session keep session cookies.
- MFA: the first step's choice travels in the signed `mfa_token` (`rem` claim), so the second step can't change it.
- Re-authentication, email change and refresh keep the session's kind; nothing changes for existing sessions (no `persistent` field = remembered).

## Acceptance criteria

- [x] Unticked: `Set-Cookie` carries no `Max-Age`/`Expires` on login and on every refresh; the session expires after 12 h
- [x] Ticked (or `remember` omitted): persistent cookie and 168 h, as before
- [x] Works for password, password + TOTP, passkey and Google login
- [x] Checkbox is labelled, keyboard reachable, translated in en/ru/es; axe clean
