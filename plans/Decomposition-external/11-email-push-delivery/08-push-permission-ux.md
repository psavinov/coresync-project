# E-11.08 · Push permission pre-prompt and iOS install guidance

| Field | Value |
|-------|-------|
| **ID** | E-11.08 |
| **Type** | UX |
| **Status** | 🟨 In progress |
| **Estimate** | 0.5 d |
| **Depends on** | E-11.07 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.4 |
| **Owner** | — |
| **Last updated** | (code done in I-11.15) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Soft pre-prompt before the browser dialog; never on first visit
- [x] 2. iOS: guidance to install the PWA first
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Built in I-11.15: offer after the first reminder, browser dialog only on a tap, iPhone text. Left: try it on a real iPhone and in each browser.

## Value

Users are asked at the right moment (after creating their first reminder), raising opt-in rates.

## Acceptance criteria

- [ ] No permission prompt on first visit

