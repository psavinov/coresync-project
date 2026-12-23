# E-11.07 · Service worker push handling and deep links

| Field | Value |
|-------|-------|
| **ID** | E-11.07 |
| **Type** | Story |
| **Status** | 🟨 In progress |
| **Estimate** | 1 d |
| **Depends on** | E-11.06, I-04.24 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.4 |
| **Owner** | — |
| **Last updated** | (code done in I-11.15) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `push` + `notificationclick` handlers in `sw.js`
- [x] 2. Small per-language translation tables in the SW
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Built in I-11.15: `push` and `notificationclick` in `public/sw.js`. The text comes translated from the server (encrypted), so the worker needs no tables. Left: try it with a real push.

## Value

Tapping a notification opens exactly the right screen, with text in the user's language.

## Acceptance criteria

- [ ] Click opens the deep-linked route

