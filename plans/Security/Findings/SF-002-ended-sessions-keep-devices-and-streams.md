# SF-002 · Sessions ended from the sessions list or by a password change kept their push devices and event streams

| Field | Value |
|-------|-------|
| **ID** | SF-002 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · sessions |
| **Found in** | SR-05 (manual + PoC) |
| **Reference** | ASVS V7.4.1 / V7.4.2 (session termination), CWE-613 |
| **Related tasks** | SR-04, SR-05, I-15.10, I-08.10 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Done.

## Description

`devices/service.py` promises that when a session ends its push devices are removed, and logout/reuse
detection/"log out everywhere" do that (`sessions._drop_devices`). Two other paths deleted sessions directly:
`DELETE /users/<id>/sessions/<sid>` (`auth/account.py`) and a password change that keeps the current session
(`auth/password_reset.set_password(keep_session_id=…)`). Both left the ended session's devices registered, and the
password-change path also didn't publish `session.revoked`, so the ended sessions' SSE streams stayed open until
their access token expired (≤ 15 min).

## Impact

A user who revokes a lost/stolen phone, or changes the password after a compromise, keeps that phone in the push
registry (no pushes are sent yet: FCM/APNs sender not built, so exposure today is nil) and keeps live events flowing to
the other sessions' open streams for up to 15 minutes. Low.

## Steps to reproduce / evidence

PoC (scratchpad): two native sessions, the phone registers a device, the laptop revokes the phone's session
→ `db.devices.count_documents({"session_id": phone_sid}) == 1`. Same after `POST /users/u1/password` from the laptop.

## Expected

Same clean-up as logout: devices dropped, streams of exactly those sessions closed.

## Analysis

Fix: `auth/sessions.end_sessions(user_id, ids)` drops devices, deletes the sessions (scoped to the user) and publishes
`session.revoked` per session id (only matching streams close, `events/streams.py:121`). Used by both paths. Responses
and status codes are unchanged (same 404 for unknown/foreign ids, same body); the acting session is untouched.
Regression tests: `backend/test/test_session_end_cleanup.py` (fail before the fix, pass after).

## Acceptance criteria

- [x] Revoking a session removes its devices and closes its streams
- [x] Password change ends other sessions with their devices and streams; the current one stays
- [x] API responses unchanged
