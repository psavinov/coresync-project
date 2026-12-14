# 24 · Native-app API (sign-in tokens and devices)

The iOS and Android apps aren't built yet, but their API is. These cases are for testers who use the API docs
(http://localhost:8000/api/v1/docs) or curl. Every request sends `X-CoreSync-Client: web` or the app's client name.

### API-001 · Log in for an app
- User: Free
- Steps: 1. `POST /api/v1/auth/token` with HTTP Basic (email, password) and `{"client": "ios", "grant_type":
  "password"}`.
- Expected: 200 with an access token and, in the body, `refresh_token` and `refresh_expires_at`. No cookie is set.

### API-002 · Refresh, and a reused refresh token
- User: as API-001
- Steps: 1. `grant_type: "refresh_token"` with the refresh token. 2. More than 30 seconds later, send the same
  (old) refresh token again.
- Expected: Step 1 gives a new access and refresh token. Step 2 is refused (401) and ends the session: the new
  refresh token from step 1 no longer works either. (Within 30 seconds the old token still works once more, so an
  app whose response got lost can retry.)

### API-003 · Wrong client or grant
- User: any
- Steps: 1. `client: "web"`. 2. `grant_type: "magic"`.
- Expected: 400 "client must be ios or android." and 400 naming the allowed grant types.

### API-004 · Register a device for push
- User: as API-001
- Steps: 1. `POST /api/v1/users/<id>/devices` with `{"platform": "ios", "token": "<64 hex>"}`. 2. List devices.
  3. Register the same token again.
- Expected: The device is listed once (registering again refreshes it, no duplicate).

### API-005 · Logging the app out removes its device
- User: as API-004
- Steps: 1. `POST /api/v1/auth/token/revoke` with the refresh token. 2. Log in again and list devices.
- Expected: Step 1 answers "Logged out."; the device of the ended session is gone.

### API-006 · Remove a device
- User: as API-004
- Steps: 1. `DELETE /api/v1/users/<id>/devices/<device id>`. 2. Another user tries to list this user's devices.
- Expected: Step 1 removes it. Step 2 is refused (403/404).
