# E-11.05 · VAPID keys and Web Push sender

| Field | Value |
|-------|-------|
| **ID** | E-11.05 |
| **Type** | Technical |
| **Status** | 🟨 In progress |
| **Estimate** | 1 d |
| **Depends on** | I-11.07 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.4 |
| **Owner** | — |
| **Last updated** | (code done in I-11.15) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Generate VAPID keys; store in secrets
- [x] 2. `pywebpush` sender in the delivery router; remove endpoints on 404/410
- [ ] 3. Mocked push-service harness for tests; real delivery verified via browser push services
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- The code was built in I-11.15 without pywebpush (`backend/src/web_push`, RFC 8291/8292 on `cryptography`), with a mocked push service in tests. Left: generate the production key (`python -m scripts.vapid_keys`), put it in the secret store, and see a push arrive in Chrome, Firefox and Safari.

## Value

Reminders reach users even when no CoreSync tab is open.

## Acceptance criteria

- [ ] Push received on Chrome, Firefox and Safari desktop

