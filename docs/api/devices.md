# Device registration for push (I-15.10)

Native apps register each device's push token so a later push sender (FCM/APNs) can reach it. Nothing is sent yet.

| Endpoint | |
|---|---|
| `POST /api/v1/users/<id>/devices` | `{platform: ios\|android, token, app_version?, locale?}` → the device (without `token`) |
| `GET /api/v1/users/<id>/devices` | `{items: [{_id, platform, app_version, locale, created_at, last_seen_at, this_session}]}` |
| `DELETE /api/v1/users/<id>/devices/<device_id>` | stop pushes to it; 204 |

* Call `POST` after sign-in and whenever the OS issues a new token or the app version/language changes: the same
  token updates the same device (and moves it to the signed-in user).
* A device belongs to the refresh session that registered it (`sid`). When that session ends (sign-out,
  `/auth/token/revoke`, refresh-token reuse, logout everywhere, expiry on refresh) its devices are removed.
* At most 20 per user (least recently seen dropped); 30 registrations/hour per IP.
* Collection `devices` (unique `token`); erased with the account; the data export leaves out `token`.
