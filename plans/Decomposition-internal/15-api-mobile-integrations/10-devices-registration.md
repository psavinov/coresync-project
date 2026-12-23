# I-15.10 · Device registration API

| Field | Value |
|-------|-------|
| **ID** | I-15.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-15.09 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `devices {user_id, platform, token, app_version, locale}`; register/unregister endpoints
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/devices/` (service + controller): `POST|GET /users/<id>/devices`, `DELETE /users/<id>/devices/<device_id>`; one doc per push token (unique), re-registering updates it and moves it to the signed-in user; max 20 per user; token never returned or exported. Devices carry the registering `session_id` and are dropped when that session ends (hooks in `auth/sessions.py`: revoke, logout, logout-all, reuse, expiry). Migration 0053; erased with the account.
- Nothing sends pushes yet (FCM/APNs sender is a later task). Tests `test_devices.py` (13). Docs `docs/api/devices.md`. `schema.d.ts` regenerated.

## Value

Prepares native push by storing each device's token, platform and locale.

## Acceptance criteria

- [x] Deleting the account removes devices

