# SR-04 · Authentication: passwords, Google sign-in, MFA, passkeys, recovery

| Field | Value |
|-------|-------|
| **ID** | SR-04 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P1 · Identity & access |
| **Estimate** | 1 d |
| **Depends on** | SR-01 |
| **Standards** | ASVS V6 (authentication), V10 (OAuth/OIDC), V11.4 (password hashing) |
| **Related tasks** | I-13.04–I-13.08, I-13.20, B-017, B-019, B-023, B-026 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. PoCs were run as throw-away tests in the test client (not committed); the confirmed ones are described in SF-003/007/008.

## Objective

Confirm no path signs someone in without proving who they are, and that recovery paths are not weaker than login.

## Scope

**In:**

- Sign-up, email verification, login (password, Google, passkey), MFA (TOTP, recovery codes), password reset, email change, account recovery, logout
- Anti-automation: per-IP and per-account throttling, ALTCHA/honeypot

**Out:** see README rules of engagement.

## Review checklist

- [x] Account enumeration: identical responses and timing on login, sign-up, reset, email change → login: same 401 + dummy-hash verify + same 429 for known/unknown (✅); forgot: same body (✅; timing differs by one token insert + enqueue, not measured on the stack: small, rate-limited 5/10 min); sign-up `EMAIL_TAKEN` accepted (A17); Google `USER_NOT_FOUND` needs a valid Google credential for that address (OK); **email change is an unthrottled oracle → SF-008**
- [x] Password policy: length (incl. multibyte, B-023), blocklist + zxcvbn on all set/change paths incl. admin-created and reset → `password_problem` on sign-up, reset (checked before the token is consumed) and change; 8–256 chars any script; context words (B-026). N/A admin-created: no admin path creates users or sets passwords (route inventory)
- [x] Hashing: algorithm/cost, pepper, rehash on login, constant-time compare → bcrypt over HMAC-SHA256(salt-keyed) (`util/passwords.py`, B-023), legacy hashes rehashed on login (conditional update); bcrypt's compare is constant-time; no pepper (owner choice, salted HMAC prevents shucking)
- [x] Brute force: per-account + per-IP limits on login, MFA code, recovery code, reset token, passkey; lockout can't be used to DoS a victim → login 10/min/IP + 20/15 min/account; MFA + recovery 10/min/IP + 5/15 min/account; reauth 5/15 min/account; reset tokens 256-bit + 10/10 min/IP; passkey 10/min/IP (no account to target). **Account lockout of password login is cheap → SF-003**
- [x] Reset / verification tokens: entropy, single use, expiry, bound to user + purpose, invalidated on password change, not logged, not leaked via Referer → `auth/email_tokens.py`: 256-bit, sha256 stored, `find_one_and_delete`, TTL 1 h/24 h, purpose in the query, new token voids older, reset tokens revoked on password change and email change; Referrer-Policy `strict-origin-when-cross-origin` on SPA and API; token travels in the body to the API (not in API URLs)
- [x] Google OIDC: `aud`/`iss`/`exp`/nonce checked, `email_verified` required, account linking can't hijack an existing password account → `verify_oauth2_token` (aud = client id, iss, exp, signature); `email_verified` required; unverified password account loses its password + sessions (BE-15). Nonce: N/A for the GIS ID-token button flow (no nonce sent); replay window = token life, only for tokens minted for our client id → accepted, noted
- [x] MFA: can't be skipped by calling the next step directly; enrolment needs re-auth; recovery codes hashed, single use; disabling MFA needs re-auth and notifies → login answers only `mfa_token` (aud `coresync-mfa`, refused as access token by `_decode`), Google/Facebook/token endpoint all go through `mfa.challenge`; reset never signs in; setup/enable/regenerate/disable need `requires_recent_auth`; codes salted-hashed, `$pull` atomically; TOTP step replay blocked. **Notification is in-app only, no email → SF-007**
- [x] Passkeys: origin/RP ID checks, sign-count/clone handling, user verification flag, credential removal requires re-auth → py_webauthn with expected origin(s) + RP ID, `require_user_verification=True`, sign count checked by the library, one-time 5-min challenges bound to purpose (+ user for registration), user-handle match, delete needs recent login. Rename only needs a token (cosmetic, OK)
- [x] Staff: MFA enforced server-side for every admin/moderator route (B-017 regression) → all 54 `/api/v1/admin/*` routes use `admin_required` (MFA enabled **and** `mfa` claim + 15-min login); `test_staff_mfa.py`
- [x] Notifications: new login, password/email/MFA changes emailed to the old address (B-018 regression) → new device, password change, email change request (to the old address, with cancel link) and completion are emailed; **MFA/passkey/recovery changes are not → SF-007**
- [x] Logout everywhere really revokes all refresh tokens → `logout_all`: `token_version += 1`, `revoke_all_sessions` (devices dropped, streams closed), current cookie cleared; native sessions included (same collection)

## Method & tools

Burp/ZAP manual, small scripts for timing, pytest for regressions

## Outputs

- Auth flow diagram with checked controls: `docs/security/threat-model.md` §1 sequence diagram (unchanged, still accurate) + checklist above
- Findings filed: SF-003, SF-004, SF-007, SF-008

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-007](Findings/SF-007-factor-changes-not-emailed.md) | MFA and passkey changes are not emailed (in-app notice only) | Medium | ⬜ Open |
| [SF-008](Findings/SF-008-email-change-enumeration-oracle.md) | Email change answers EMAIL_TAKEN before re-auth, unthrottled | Medium | ⬜ Open |
| [SF-003](Findings/SF-003-account-login-throttle-lockout.md) | Per-account login throttle can lock a known email out | Low | ⬜ Open |
| [SF-004](Findings/SF-004-dormant-facebook-login-parity.md) | Dormant Facebook login lacks Google's protections | Low | ⬜ Open |

## Summary

**Covered:** sign-up, verification, login (password, Google, Facebook, passkey, native token endpoint), TOTP + recovery
codes, re-auth, reset, email change, security alerts, logout everywhere, staff gate — by reading every module in
`backend/src/auth` and `decorator/`, the route inventory, and throw-away PoC tests in the test client.

**Solid:** hashing (B-023), uniform login errors with dummy hash, per-account throttles, single-use hashed email tokens,
MFA can't be bypassed by any login path (including the native token endpoint and Google), passkeys configured strictly,
staff routes all need MFA-backed recent logins, sensitive changes need a recent login.

**Gaps:** factor changes aren't emailed (SF-007), email change leaks account existence at API speed (SF-008), cheap
password-login lockout (SF-003), dormant Facebook login (SF-004). None is fixed here: each fix changes user-visible
behaviour, which this pass was asked not to do.

**Uncertain:** forgot-password timing on the real stack (not measured); `verify_oauth2_token` clock-skew default.

**Diagram:** the login/refresh sequence in `docs/security/threat-model.md` (§1) still matches the code; MFA, passkey and
token-endpoint branches are described in N1–N3 there.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
