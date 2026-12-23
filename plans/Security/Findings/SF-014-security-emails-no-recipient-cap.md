# SF-014 · Security emails have no per-account cap: email-change confirmations to any address, reset mails per IP only

| Field | Value |
|-------|-------|
| **ID** | SF-014 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | Yes: per-user/per-account limits, tested in the suite |
| **Area** | Backend · auth / email delivery |
| **Found in** | SR-10 (manual + PoC) |
| **Reference** | ASVS V2.4.1 (anti-automation), OWASP API4 (unrestricted resource consumption), CWE-799 |
| **Related tasks** | SR-10, SF-008, SR-14, B-018 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 5a88f6f (with SF-008): email-change requests capped 3/h per account (429, no mail); `/auth/forgot` sends at most 3 reset mails per account per hour whatever the IP (silently dropped, same SENT answer); the confirmation to the unconfirmed new address no longer carries the account name (templates en/ru/es rebuilt). Tests in `test_email_change.py`. Per-recipient outbox cap not added: both senders are now capped at the source.
- Decision (owner, REPORT.md §3): Fix before launch.
- Not fixed in the review pass (adds limits = behaviour change). Same root as SF-008: one per-user limit on the email-change branch fixes both.

## Description

`PATCH /users/<id>` with a new `email` (`controller/user_controller.py:130-151`) has no rate limit; within the
15-minute recent-login window every call sends "Confirm your new email address" to the **new** address (anyone's) and
a notice to the current one (`auth/email_change.request_email_change`). The email greets the recipient with the
sender's account `name` (≤100 chars, free text). Separately, `POST /auth/forgot` is limited per IP only
(5/10 min), so many IPs can flood one known account with reset emails. No per-recipient cap exists in
`email_delivery`.

## Impact

One free account (re-login every 15 min) can use CoreSync's signed, DKIM-aligned mail as an unlimited sender to
arbitrary addresses with attacker-chosen text in the greeting ("Your account is locked. Call …"): harassment / mail
bombing of third parties, phishing with our domain's reputation, and sender-reputation damage that hurts delivery of
everyone's security mail. Likelihood medium × impact medium → Medium.

## Steps to reproduce / evidence

PoC (test client, memory backend): name set to "Your account is locked. Call +1 555 0100 now", then 30 ×
`PATCH /users/u1 {"email": "victim{0|1}@example.org"}` → 30 × 200, **60 emails, 30 to the victim addresses**, the
injected name in each body.

## Expected

A tight per-user limit on email-change requests (e.g. 3/hour) and a per-account cap on reset emails (e.g. 3/hour,
silently dropped beyond it, same `SENT` answer); optionally a per-recipient cap in the outbox for security templates.

## Analysis

`rate_limit` keys on IP; add a user-keyed variant (as `admin` uses `rate_limit.hit(("admin", user_id), …)`) for the
email-change branch and `FailureThrottle`-style per-account counting for `/auth/forgot`. Consider dropping the free-text
name from emails sent to an unconfirmed address.

## Acceptance criteria

- [x] N+1-th email-change request within the window → 429, no email sent (test)
- [x] Reset emails per account capped regardless of client IP, response unchanged (test)
