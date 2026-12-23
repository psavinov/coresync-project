# I-11.11 · Spam-complaint (ARF/FBL) handling

| Field | Value |
|-------|-------|
| **ID** | I-11.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-11.10 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Parse ARF reports from the FBL mailbox; mark `complained`
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/email_delivery/complaints.py`: `parse_arf` (multipart/report feedback-report; user from the VERP Original-Mail-From or the attached Return-Path, else Original-Rcpt-To / To), `apply_complaint` (`users.email_complained_at`, every non-transactional `email_preferences` false, `subscribed_to_news` false, marketing consent withdrawn with source `complaint`). `bounces.process_message` falls back to ARF, so the bounce mailbox job handles both: alias fbl@ / abuse@ to that mailbox.
- Sending: `unsubscribe.wants()` is false for complained users; the outbox now skips any non-transactional category the user doesn't want (also covers I-11.09 opt-outs).
- Tests: `backend/test/test_complaints.py`.

## Value

Users who mark us as spam are unsubscribed from everything non-transactional.

## Acceptance criteria

- [x] Complained users receive only transactional mail

