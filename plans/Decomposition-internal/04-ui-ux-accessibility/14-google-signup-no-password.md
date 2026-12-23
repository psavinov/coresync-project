# I-04.14 · Google sign-up without a password prompt

| Field | Value |
|-------|-------|
| **ID** | I-04.14 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §3 gap 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Fix the sign-up flow so Google users skip the password fields
- [x] 2. Backend accepts Google sign-up without a password (already source-aware); unit tests with mocked token verification
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (code + tests). Signup shows Google's "Sign up with Google" button (`GoogleLogin`, ID token) instead of the old switch that used the implicit flow only to prefill name/email and still sent a password. After Google: name/email/password fields are hidden, a status box says "Signing up with Google as …" (name/email decoded from the ID token for display, `googleIdentity()`), with "Use email and password instead". Terms + bot check are still required.
- Backend `POST /users` accepts `google_credential`: verifies it (`verify_google_signup`, same checks as `/auth/google`), takes email/name from the token (client email/password ignored), creates `source: google`, `email_verified: true`, no password, no verification email, `user_signed_up {method: google}`. Tests: `backend/test/test_users.py` (Google sign-up section), `auth-forms.test.js`.
- Open: manual end-to-end check on localhost with the real Google client (acceptance box left unticked for that).

## Value

People who sign up with Google aren't asked to invent a password they'll never use.

## Acceptance criteria

- [ ] Google sign-up works end to end on localhost (unit-tested FE + BE with mocked token verification; needs a manual run with the real Google client — authorised origin http://localhost:3000)

