# SF-046 · Google sign-in finds the account by email address only: the Google account id (`sub`) is never stored or checked

| Field | Value |
|-------|-------|
| **ID** | SF-046 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: backend change with a backfill at next login |
| **Area** | Backend · auth |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | ASVS V10.5.2 (identify the user by `iss` + `sub`, not by reassignable claims); CWE-290; OpenID Connect Core §5.7 |
| **Related tasks** | SR-04, SF-004, BE-15, I-04.14, I-13.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by code review.
- Fixed in `f6d5cf0`. `verify_google_id_token` requires `sub`; `bind_google_account` stores `users.google_sub` at Google sign-up or the first Google login and afterwards accepts only that `sub` (login, mobile token grant, re-auth). Mismatch → 401 `GOOGLE_ACCOUNT_MISMATCH` + `login_failed` security event (`reason: google_sub_mismatch`). A password reset or confirmed email change clears the binding. Unique sparse index (migration 0062). Tests in `test_google_account_binding.py`; error code in docs and en/es/ru translations.

## Description

`/auth/google`, the `google` grant of `/auth/token`, Google sign-up and Google re-authentication verify the ID token and then use only its `email` (`auth/auth_controller.py:215-240`, `controller/user_controller.py:104-112`, `auth/reauth.py:33-38`): `find_user_by_email(google_user["email"])`. The token's `sub` (Google's stable, never-reused account id) is not saved on the user and not compared later. Any Google account that presents a verified token for that address signs in, and signing in with Google to an existing password account links it silently (`source: "google"`).

## Impact

Email addresses are reassignable; `sub` is not. If an address passes to someone else (a company or university Google Workspace re-issues `name@company.com`; a Workspace domain lapses and is registered again; a Google account is deleted and the non-Gmail address is attached to a new one), the new holder signs in to the previous person's CoreSync account: values, goals and chats (special-category data), without the password. TOTP, when the user turned it on, still stops this; passkeys and password don't. Unlikely for consumer Gmail addresses, realistic for work addresses over time: Low.

## Steps to reproduce / evidence

1. `grep -rn "google_sub\|\[\"sub\"\]\|get(\"sub\")" backend/src/auth backend/src/controller backend/src/util/google_auth.py` → no use of the Google `sub`.
2. Test: sign up with a Google token `{sub: "A", email: e}`; then call `/auth/google` with a valid token `{sub: "B", email: e}` → session for the same account.

## Expected

The first Google sign-in stores `google_sub`; later Google sign-ins and Google re-authentication must present the same `sub`. A different `sub` for a known address doesn't sign in: it falls back to an email-confirmed linking step (link sent to the address, as for a password reset) and a security notification.

## Analysis

Store `google_sub` at sign-up and backfill at the next successful Google login of accounts that have none (unique sparse index). On mismatch: 401 with a code the SPA explains ("this Google account isn't the one linked; use the email link"), `security_event("login_failed", reason="google_sub_mismatch")`. Re-authentication (`_google_matches`) compares `sub` too. Add a row to the threat model (section A) and the ASVS sheet.

## Acceptance criteria

- [x] `google_sub` saved at sign-up and backfilled at login; unique index
- [x] A token with another `sub` for the same email doesn't start a session or pass re-auth (tests); the mismatch is a security event
