# SF-019 · Inbound support mail trusts the From header: spoofed mail opens tickets linked to any account

| Field | Value |
|-------|-------|
| **ID** | SF-019 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: authserv-id becomes config (SUPPORT_AUTHSERV_ID); unset = unverified, safe default |
| **Area** | Backend · support inbound mail |
| **Found in** | SR-14 (manual; behaviour asserted by an existing test) |
| **Reference** | ASVS V2.3 / V14 (trust boundaries), CWE-290 (authentication bypass by spoofing), RFC 8601 (Authentication-Results) |
| **Related tasks** | SR-14, SR-20, I-11.13, B-020 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 3037f84: new config `SUPPORT_AUTHSERV_ID`; `support/inbound.sender_verified` reads only the topmost `Authentication-Results` header and only if it carries that id (dmarc=pass for the From domain or aligned dkim=pass; dmarc=fail never), and Reply-To must equal From. Unverified mail → ticket `user_id: None`, `sender_verified: false` (also on each message), and can't continue a verified/linked/widget ticket. Unset id = nothing verified (safe default). Admin API returns the field (no SPA admin UI exists). Runbook `support-tickets.md`: configuration + identity check before account actions. Tests in `test_support_mailbox.py` (6 spoof variants, forged lower header, aligned DKIM, Reply-To mismatch, threading). Rollout: set SUPPORT_AUTHSERV_ID to the receiving server's id.
- Decision (owner, REPORT.md §3): Fix.
- Needs the receiving MTA's authserv-id (deployment config) to trust Authentication-Results; then code + staff UI marker.

## Description

`support/inbound.process_message` files mail by its `From` address only. A new mail becomes a ticket that
`create_ticket` links to the account with that address (`user_id`), and a mail continues a ticket when the `From`
equals the ticket's address and it names the ticket (reference in the subject or our Message-ID). No SPF/DKIM/DMARC
result is read (no `Authentication-Results` handling anywhere), and the ticket doesn't record whether the sender was
authenticated. Bounces and complaints are protected by signed VERP (B-020 holds); support mail is not.

## Impact

Anyone can open a support ticket that staff see as coming from a given user's account, e.g. asking to delete the
account, change the email, or describing fake abuse, and staff have no signal that it's unauthenticated. Replies go to
the real address, so the attacker doesn't read them; harm depends on what staff do on request (the runbook
`docs/runbooks/support-tickets.md` has no identity-check step). Writing into an existing ticket also needs its 5-character
reference. Likelihood low × impact medium → Low.

## Steps to reproduce / evidence

`backend/test/test_support_mailbox.py::test_new_mail_opens_a_ticket_linked_to_the_account`: a plain message with
`From: carol@example.com` and no authentication headers is linked to user `c1`. Code: `support/inbound.py:138-163`,
`support/service.py:76-77`.

## Expected

Only mail whose sender domain passed DMARC (per our MTA's `Authentication-Results`) is linked to an account or
appended to a ticket; anything else becomes an unlinked ticket marked "sender not verified", and the runbook tells
staff to verify in-app before account actions.

## Analysis

Parse `Authentication-Results` added by our own receiving server (config `SUPPORT_AUTHSERV_ID`, ignore other
instances), store `sender_verified` on the ticket/message, link `user_id` only when verified, show a badge in the admin
UI, update the runbook. The widget path (`source: widget`) is already authenticated by session.

## Acceptance criteria

- [x] Unauthenticated mail → ticket with `user_id: None`, `sender_verified: false` (test); DMARC-pass mail keeps today's behaviour (test)
- [x] Runbook has an identity-verification step for account changes requested by email
