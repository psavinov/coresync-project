# Native-app sign-in: refresh tokens in the body (I-15.09)

Browsers keep the httpOnly refresh cookie (plans/03). Native apps (the Capacitor wrapper, later native code) can't
use it, so they call one token endpoint and keep the refresh token in the OS keychain/keystore (e.g. Capacitor
Secure Storage), never in web storage.

`POST /api/v1/auth/token`, JSON body `client` = `ios` | `android` and `grant_type`:

| grant_type | input | notes |
|---|---|---|
| `password` | HTTP Basic `email:password` | same limits/throttles as `/auth/login`; may answer `{mfa_required, mfa_token}` |
| `mfa` | `mfa_token` + `code` or `recovery_code` | second step, as `/auth/mfa` |
| `google` | `credential` (Google ID token) | as `/auth/google` |
| `refresh_token` | `refresh_token` | rotates; as `/auth/refresh` |

Success = the usual session JSON (profile + 15-min access `token`) plus `refresh_token` and `refresh_expires_at`
(the session's absolute expiry, 168 h by default). `Cache-Control: no-store`; no `Set-Cookie`.

* **Rotation**: every refresh returns a new `refresh_token`; store it before using the access token.
* **Reuse detection**: presenting an already-rotated token (after the 30 s grace) revokes the whole session; the
  app must sign in again. Within the grace a retry (the previous response was lost) gets a new token.
* **Transport binding**: sessions created here are marked with `client` and refresh only through this endpoint;
  browser sessions only through the cookie.
* **CSRF**: no `X-CoreSync-Client` header needed (nothing ambient is sent). Requests with an `Origin` other than
  `TOKEN_ENDPOINT_ORIGINS` (default `capacitor://localhost, ionic://localhost, https://localhost`) get 403
  `ORIGIN_NOT_ALLOWED`, so ordinary web pages can't pull a refresh token into JS.
* **Logout**: `POST /api/v1/auth/token/revoke {refresh_token}` (always 200) ends that session;
  `POST /api/v1/auth/logout-all` with the bearer token alone ends every session.

Not covered yet: passkey sign-in and sign-up through this endpoint (the app can sign up via `/users` and then use
the `password` grant).
