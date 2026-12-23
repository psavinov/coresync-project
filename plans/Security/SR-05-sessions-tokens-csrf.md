# SR-05 · Sessions, tokens and CSRF

| Field | Value |
|-------|-------|
| **ID** | SR-05 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P1 · Identity & access |
| **Estimate** | 0.5 d |
| **Depends on** | SR-04 |
| **Standards** | ASVS V7 (session), V9 (self-contained tokens), V3.5 (CSRF / origin) |
| **Related tasks** | I-13.18, B-022, B-024, B-025, B-029 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-001, SF-002, SF-005.
- Done. SF-002 fixed with regression tests (`backend/test/test_session_end_cleanup.py`).

## Objective

Tokens can't be forged, replayed across services, or stolen and used beyond their intended life.

## Scope

**In:**

- Access JWT, refresh cookie, SSE/events token, mobile/API tokens, email-link tokens, unsubscribe tokens, Stripe/webhook signatures

**Out:** see README rules of engagement.

## Review checklist

- [x] JWT: algorithm pinned (no `none`/HS↔RS confusion), `aud`/`typ`/`iss`/`exp` checked on every consumer (B-022 regression), key rotation (I-13.18) works and old keys retire → `algorithms=["HS256"]` on both decoders; `exp/sub/iss` required; `aud` + `token_use` enforced for access tokens, MFA tokens need `aud=coresync-mfa` (`test_token_audience.py`); one consumer path (`authenticate`) for API and events; `kid` picks the key, `SECRET_KEY_PREVIOUS` retires when unset (`test_secret_rotation.py`). Note: tokens with neither `aud` nor `token_use` are accepted until `LEGACY_ACCESS_TOKENS_UNTIL` = (needs `SECRET_KEY`, no legitimate issuer left; delete the branch after that date as its docstring says)
- [x] Refresh: rotation with reuse detection, bound to device/session record, absolute lifetime, revoked on password change and logout (B-025 owner decision recorded) → `auth/sessions.py`: rotate every refresh, 30 s grace, reuse revokes the session; transport-bound (cookie vs native body); absolute 168 h from login; no idle timeout (B-025 accepted, A23); password change/reset end other sessions; logout ends this one. Native grace path re-issues within 30 s by design (documented trade-off)
- [x] Cookie flags: `__Secure-`/`__Host-`, Secure, HttpOnly, SameSite, Path, no Domain widening (B-024 regression) → `__Secure-cs_refresh`, HttpOnly, Secure (forced outside dev by config), SameSite=Lax default (None needs Secure), Path `/api/v1/auth` + `/auth`, Domain only if `COOKIE_DOMAIN` set; legacy plain cookie read (`test_cookie_prefix.py`)
- [x] CSRF: every state-changing cookie-authenticated route protected (SameSite + Origin check or token); CORS doesn't undo it → only refresh/logout/logout-all/reauth read the cookie; all call `require_same_origin_client` (custom header forces a preflight; Origin allowlist); `CORS_ORIGINS="*"` refused outside dev (`config.py`), so credentials are never reflected to any origin; every other route is bearer-only
- [x] Tokens never in URLs (SSE query strings, email links → short-lived, one-time), logs, analytics or error reports → SSE uses the Authorization header; email links carry one-time tokens to the SPA, sent to the API in the body; app logs redact bearer/JWT/`token=`; **but URL-credential routes (calendar feed, avatar/storage signed URLs, unsubscribe) land in gunicorn/nginx access logs → SF-001**. Unsubscribe tokens never expire (scope: marketing categories only; accepted)
- [x] Session list + revoke (plan 05) actually kills access tokens within their TTL; admin can terminate sessions → access tokens carry `sid` and die at once when the session is gone; **revoked sessions kept their push devices / streams → SF-002 fixed**; **no staff session termination → SF-005**
- [x] Clear-Site-Data on logout (B-029 regression); tokens not persisted in localStorage → `Clear-Site-Data: "cache", "storage"` on logout/logout-all (`test_cookie_sessions.py`); SPA keeps the access token in memory; localStorage holds only UI prefs, a session hint flag and an offline profile stub (id, name, language), cleared on logout

## Method & tools

jwt_tool, Burp, browser devtools

## Outputs

- Token inventory table (type, lifetime, storage, audience, revocation): Summary above
- Findings filed: SF-001, SF-002 (fixed), SF-005

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-001](Findings/SF-001-access-logs-raw-paths-url-tokens.md) | Gunicorn/proxy access logs keep raw paths with user ids and URL credentials | Medium | ⬜ Open |
| [SF-002](Findings/SF-002-ended-sessions-keep-devices-and-streams.md) | Ended sessions kept push devices and event streams | Low | ✅ Fixed |
| [SF-005](Findings/SF-005-no-staff-session-termination.md) | Staff can't terminate a user's sessions | Low | ⬜ Open |

## Summary

**Token inventory**

| Token | Lifetime | Storage (client / server) | Audience / binding | Revocation |
|---|---|---|---|---|
| Access JWT (HS256, `kid`) | 15 min | SPA memory; native memory / nothing server-side | `aud=coresync-api`, `token_use=access`, `sid`, `ver` | session delete (sid), `token_version` bump |
| MFA challenge JWT | 5 min | client memory | `aud=coresync-mfa`, `ver` | `token_version` bump |
| Refresh (browser) `sid.secret` | 168 h absolute | `__Secure-cs_refresh` HttpOnly cookie / sha256 in `sessions` | cookie transport only, Origin + custom header | rotation, reuse detection, logout, password change |
| Refresh (native) | 168 h absolute | OS keychain / sha256 in `sessions` (`client`) | body transport only; `/auth/token` Origin allowlist | same + `/auth/token/revoke` |
| Email tokens (verify / reset / change / cancel) | 24 h / 1 h | link → SPA → API body / sha256 in `email_tokens` | purpose + user (+ address) | single use, newer voids older, password/email change |
| Unsubscribe token | no expiry | email link `?t=` / stateless (itsdangerous, dual key) | user + category, marketing categories only | key rotation |
| Calendar feed token | until rotated | calendar app URL / sha256 + Fernet | one user, read-only | rotate / revoke |
| Avatar / storage signed URLs | ≤ 1 h / minutes | URL / stateless signature | one key + operation | expiry |
| WebAuthn challenge state | 5 min | client / `webauthn_challenges` | purpose (+ user) | single use |
| Webhook signing secret | until rotated | user's server / stored per webhook | HMAC on each delivery | rotate endpoint |
| ALTCHA | short | form / `altcha_used` | one use | TTL |

**Solid:** JWT handling (pinned algorithm, audience separation, rotation), refresh rotation with reuse detection and
transport binding, cookie flags, CSRF design for the four cookie routes, no tokens in browser storage, Clear-Site-Data.

**Fixed here:** SF-002 (ended sessions now drop devices and close their streams; responses unchanged).

**Open:** URL credentials in raw access logs (SF-001), no staff session termination (SF-005). The legacy no-`aud`
access-token branch expires: delete it then.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
