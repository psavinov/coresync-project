# I-08.05 · Notification preferences API

| Field | Value |
|-------|-------|
| **ID** | I-08.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-08.02 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.4, 11 §11.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET/PATCH /users/{id}/notification-preferences` per type × channel (in_app, push, email off/instant/daily/weekly), quiet hours, morning summary time
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/preferences.py` on `notification_preferences` (`_id` = user id; type keys stored with `_` for `.`; in the deletion cascade): `get` merges `DEFAULTS` (in-app on; push on for reminders, invites, messages, security; email off except security instant), `update` (strict `PreferencesPatch`: type and channel enums, email off/instant/daily/weekly, quiet hours `HH:MM` start ≠ end, morning summary `HH:MM`, null clears; security in-app/email locked), `allows(prefs, type, channel)`, `in_quiet_hours(prefs, local_time)` (wraps midnight) for the router I-11.07.
- API: `GET/PATCH /users/<id>/notification-preferences`. Settings UI not built yet (no task of its own: add with the Settings revamp).
- Tests: `backend/test/test_notification_preferences.py`.

## Value

Users choose which notifications reach them on which channel, plus quiet hours.

## Acceptance criteria

- [x] Validation of enums and time ranges

