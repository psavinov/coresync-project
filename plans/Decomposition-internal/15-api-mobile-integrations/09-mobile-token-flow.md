# I-15.09 · Mobile refresh-token flow (`/auth/token`)

| Field | Value |
|-------|-------|
| **ID** | I-15.09 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.2 Token transport |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /api/v1/auth/token {client: ios|android}` returns refresh token in body
- [x] 2. Same session rotation and reuse detection; CSRF only for cookie flow
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/auth/token_endpoint.py`: `POST /api/v1/auth/token {client, grant_type: password|mfa|google|refresh_token}` reuses the browser views (limits, throttles, audit) with `g.token_client` set; `auth/sessions.py` delivers the refresh value to the body instead of the cookie, marks sessions with `client` and binds them to their transport. Same rotation + reuse detection; in the grace window a mobile retry gets a fresh token (lost responses). `POST /auth/token/revoke`; `logout-all` needs CSRF only with a refresh cookie. Browser Origins outside `TOKEN_ENDPOINT_ORIGINS` (default Capacitor web views) → 403 `ORIGIN_NOT_ALLOWED`.
- Tests `test_mobile_auth.py` (15). Docs `docs/api/mobile-auth.md`, error-codes.md, `.env.example`.
- Open: passkey sign-in and sign-up through the token endpoint (for the Capacitor app, I-15.10+).

## Value

Native apps can authenticate safely without browser cookies.

## Acceptance criteria

- [x] Reused refresh token revokes the session

