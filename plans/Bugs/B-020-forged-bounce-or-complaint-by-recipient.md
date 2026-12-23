# B-020 · Forged bounce/complaint reports are trusted by recipient address (no VERP needed)

| Field | Value |
|-------|-------|
| **ID** | B-020 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · email delivery (`email_delivery/bounces.py`, `complaints.py`) |
| **Found in** | I-13.14 threat model (A21) |
| **Related tasks** | I-11.10, I-11.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found: `apply_bounce` / `apply_complaint` look the user up by `_id` from a verified VERP address, **else** by the report's recipient email.
- Fixed: `apply_bounce` / `apply_complaint` return `"unsigned"` (logged at INFO, no DB change) when the report has no valid VERP signature; the recipient fallback is gone. Reproduced with the unit fixtures (unsigned, tampered signature, signature of another id) rather than GreenMail: same parser path. Tests: `test_bounces.py::test_unsigned_or_tampered_bounces_never_flag_a_user`, `test_complaints.py::test_unsigned_complaints_never_unsubscribe_a_user`; existing tests now use signed reports. Threat model A21 updated.

## Description

The bounce mailbox accepts DSNs and ARF reports from anyone who can send it mail. When a report has no valid VERP signature, the code falls back to the `Final-Recipient` / original recipient address, so a hand-written DSN marks any user `undeliverable` (sending stops, banner shown) and a fake ARF unsubscribes them from non-transactional email.

## Steps to reproduce

1. `docker compose --profile mail up -d greenmail`, point the worker at it. 2. Send a DSN (multipart/report, `Action: failed`, `Status: 5.1.1`, `Final-Recipient: rfc822; victim@example.com`) to the bounce mailbox from any address. 3. After `read_bounce_mailbox`, the victim's `email_status` is `undeliverable`.

## Expected

Reports without a valid VERP signature are ignored (or at most counted as a soft signal), never enough to flag or unsubscribe a user.

## Actual

The recipient fallback flags the user.

## Analysis

Every email to a known user already carries the VERP return path, so genuine reports for our mail always have the signature. Drop the recipient fallback for hard actions (keep it only for logging/metrics), or require that the recipient fallback also matches a recent `deliveries` record to that address. Update the I-11.10/11 tests.

## Acceptance criteria

- [x] A DSN or ARF without a valid VERP signature doesn't change `email_status` or email preferences; signed ones still do
