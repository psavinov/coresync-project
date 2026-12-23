# Plan: move the login token out of browser storage

> **Status: implemented.** BE: `auth/sessions.py`, plus changes to `auth/tokens.py`, `auth/auth_controller.py` (refresh, logout, new `/auth/logout-all`), the user signup/delete flows, the config, CORS and indexes. Tests: 349 passed (`test/test_cookie_sessions.py`, 28 tests). FE: `util/api/client.js`, `util/api/user.api.js`, `context/AuthContext.js` (session in memory only, plus an `initializing` flag), Header and Main (no logged-out flash), and "Logout everywhere" in ProfileBar. Tests: 354 passed. A manual check against a temporary real MongoDB, using a cookie-jar HTTP client, covered cookie flags, rotation, CSRF/Origin blocking, replay revocation, immediate logout, logout-all and hashed storage. All 16 checks passed.
>
> **Behaviour changes:** access tokens now last 15 minutes. `/auth/logout` ends *this* device's session (use `/auth/logout-all` for every device). Refresh works only through the cookie plus the `X-CoreSync-Client` header. A wildcard `CORS_ORIGINS` is now a startup error outside dev mode. Everyone has to log in once after deploying, because old sessionStorage tokens are deleted.

Follows on from FE-08 and BE-16. Today the 45-minute JWT and the profile sit in `sessionStorage`, where any XSS can read them and send them elsewhere.

## Target design

| Piece | Where it lives | Lifetime |
|-------|----------------|----------|
| **Access token** (JWT, `sid` claim) | JS memory only; sent as `Authorization: Bearer` | 15 min (`ACCESS_TOKEN_MINUTES`) |
| **Refresh token** (opaque, `<session_id>.<secret>`) | `cs_refresh` cookie: `HttpOnly; Secure; SameSite=Lax; Path=/auth` | until `SESSION_MAX_AGE_HOURS` after login |
| **Session record** | `sessions` collection; only the SHA-256 of the secret is stored, with a TTL index on `expires_at` | same as the refresh token |

Flow: login, signup and Google login create a session, set the cookie, and return the profile plus an access token. The FE keeps the access token in memory and calls `POST /auth/refresh` (cookie only) on page load and shortly before the token expires. `POST /auth/logout` revokes this session and clears the cookie. `POST /auth/logout-all` revokes every session of the user.

## Backend
1. `auth/sessions.py`: create, rotate and revoke sessions; set and clear the cookie through `after_this_request`.
2. **Rotation on every refresh, with reuse detection.** A refresh secret that has already been used revokes the whole session, so a stolen cookie only works once. A 30-second grace period for the previous secret covers two tabs refreshing at the same moment.
3. Access tokens carry a `sid` claim. `authenticate()` rejects a token whose session was revoked, so logout takes effect immediately. Tokens without `sid` (issued before this change, ≤ 45 min old) are still accepted for one TTL.
4. **CSRF protection.** Endpoints that use the cookie (`/auth/refresh`, `/auth/logout*`) require the `X-CoreSync-Client` header, which cross-site forms can't send, and an `Origin`, if present, that is on the CORS allow-list. Combined with `SameSite=Lax` and `Path=/auth`, the cookie never acts as API authentication.
5. CORS sends `supports_credentials` and allows the custom headers. A wildcard `CORS_ORIGINS` becomes a startup error outside dev mode, because credentials must never be allowed for every origin.
6. Config: `COOKIE_SECURE` (default on, off in dev), `COOKIE_SAMESITE` (`Lax`; `None` requires Secure), `COOKIE_DOMAIN`, `ACCESS_TOKEN_MINUTES`.
7. Account takeover (BE-15), logout-all and user deletion also delete all sessions.

## Frontend
1. The API client sends `credentials: 'include'` and `X-CoreSync-Client: web`.
2. AuthContext keeps the session in React state only. On mount it calls `refresh()` to restore the session (with an `initializing` flag), but only if a non-secret "has session" hint is set in `localStorage`, to avoid a pointless 401 for anonymous visitors.
3. A refresh timer runs before access-token expiry; any 401 logs the user out; logout calls the API, which clears the cookie.
4. Logging out in one tab logs out the other tabs (a `storage` event on the hint).
5. Nothing secret is written to `sessionStorage` or `localStorage` again. Old `coreSyncProfile` entries are deleted on load.

## Deployment notes
- The SPA and the API must be **same-site** for `SameSite=Lax` (e.g. `coresync.me` + `api.coresync.me`, or `localhost:3000` + `localhost:8000` in dev). Across different sites, use `COOKIE_SAMESITE=None` (Secure is then required).
- The API must be served over HTTPS in production, because the cookie is `Secure`.

## Tests
- **BE:** cookie attributes, rotation, reuse detection plus grace period, logout and logout-all, revoked `sid` rejected, CSRF header and Origin checks, session expiry, takeover and deletion revoke sessions, config validation.
- **FE:** nothing stored in web storage, restore on reload through refresh, the "has session" hint, cross-tab logout, the client sends credentials and the CSRF header.
