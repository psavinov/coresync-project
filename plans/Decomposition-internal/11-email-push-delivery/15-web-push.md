# I-11.15 · Web Push: sender, subscriptions, service worker, permission

| Field | Value |
|-------|-------|
| **ID** | I-11.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 3 d |
| **Depends on** | I-11.07, I-08.22 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Sender: VAPID (RFC 8292) and aes128gcm (RFC 8291) on `cryptography`, no new dependency; off without keys
- [x] 2. Subscriptions API, one per browser, removed with the session, on 404/410 and with the account; only known push hosts
- [x] 3. Service worker: show, click opens the right page
- [x] 4. Settings switch and an offer after the first reminder; iPhone: install first
- [x] 5. Tests, test plans, docs, runbook for keys
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. backend/src/web_push (crypto, service, text.json); browsers are devices with platform web. Off until VAPID_PRIVATE_KEY is set (python -m scripts.vapid_keys; runbook secret-rotation.md). RFC 8291 vector passes. Not verified: delivery through the real browser push services (E-11.05). Privacy policy version names the push services, so every user is asked to accept it once.

## Value

Reminders reach people with no CoreSync tab open. Implements the code of E-11.05 to E-11.08; delivery through the real browser push services is verified there.

## Acceptance criteria

- [x] RFC 8291 test vector passes
- [x] No permission dialog without a tap
