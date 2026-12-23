# E-11.06 · Push subscriptions API

| Field | Value |
|-------|-------|
| **ID** | E-11.06 |
| **Type** | Story |
| **Status** | 🟨 In progress |
| **Estimate** | 0.5 d |
| **Depends on** | E-11.05 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.4 |
| **Owner** | — |
| **Last updated** | (code done in I-11.15) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `push_subscriptions` collection + subscribe/unsubscribe endpoints
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Built in I-11.15 on the existing `devices` collection (platform `web`): POST/DELETE `/users/<id>/devices`, removed on 404/410, logout and account deletion (tests in `test_web_push.py`). Left: see a stale endpoint cleaned up with a real push service.

## Value

Each browser/device a user allows can receive push.

## Acceptance criteria

- [ ] Stale endpoints cleaned up

