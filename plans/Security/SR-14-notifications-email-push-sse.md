# SR-14 · Notifications: email, push, SSE, inbound mail

| Field | Value |
|-------|-------|
| **ID** | SR-14 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P3 · Feature deep dives |
| **Estimate** | 0.5 d |
| **Depends on** | SR-05 |
| **Standards** | ASVS V7, V14.2; email auth (SPF/DKIM/DMARC) |
| **Related tasks** | plans 08, 11, B-012, B-013, B-018, B-020 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-002, SF-007, SF-014, SF-018, SF-019.
- Done. SF-018 (reminder subject) and SF-019 (inbound From spoofing) open; both need an owner decision or deployment config.

## Objective

Messages reach only the right person, carry no more personal data than needed, and inbound channels can't be spoofed.

## Scope

**In:**

- Transactional email, digests, push notifications, SSE streams, unsubscribe, bounces/complaints, support inbound mail

**Out:** see README rules of engagement.

## Review checklist

- [x] Email content minimal → templates carry name, links and the notification line; security mails have no planning text; weekly AI notice has no text; invite/message lines say "Someone from the community" / the contact's name only. **Reminder subject is `Reminder: {{ summary }}` (user's action text) → SF-018**. Push: N/A, the sender isn't built (tokens stored only, I-15.10)
- [x] Links → email tokens are random, stored as sha256, purpose-bound, TTL 1–24 h and one-time (`auth/email_tokens.py`, SR-04); no auto-login links. Unsubscribe tokens are signed per user **and** category, transactional categories refused, a GET never unsubscribes (confirmation page POSTs; RFC 8058 one-click POST) (`email_delivery/unsubscribe.py`, `controller/unsubscribe_controller.py`); they don't expire by design (old emails must keep working) and can only turn one category off
- [x] SPF/DKIM/DMARC → own Postfix signs everything with OpenDKIM, `milter_default_action = tempfail` (unsigned mail is never sent), open relay closed (`permit_mynetworks, reject`), VRFY off (`mail/main.cf`, `mail/opendkim.conf`); SPF/DMARC/PTR are DNS work documented for production in `docs/deployment-options.md` (C10) and tracked as E-11
- [x] Bounce/complaint/inbound → bounces and ARF complaints need a valid VERP HMAC; unsigned reports ignored (B-020 regression holds, `email_delivery/complaints.py`, `bounces.py`). Support inbound: attachments dropped (count noted), HTML converted to text (scripts/styles removed, tags stripped) and shown as text in the admin UI, auto-replies and own addresses ignored, duplicate Message-IDs skipped. **Sender identity is the unauthenticated `From` header (no SPF/DKIM/DMARC result read) → SF-019**
- [x] Push → N/A for payloads (no sender). Subscriptions: `devices` rows dropped when their session ends (logout, sessions list, password change: `auth/sessions._drop_devices`, SF-002 fix) and deleted with the account (`OWNED_BY_USER_ID`)
- [x] SSE → each stream authenticates the access token + session (`auth.tokens.authenticate(with_claims=True)`); per-user channels via Redis pub/sub (`events/streams.py` dispatches by `user_id`); max 5 streams per user (oldest closed), 50 per IP per process (429); `session.reauth` at token expiry; `session.revoked` closes matching streams at once (SF-002 fix); chat events carry ids only
- [x] Preferences → email off by default for every type except security alerts (locked on); marketing needs `subscribed_to_news` (opt-in, false by default) and is withdrawn by unsubscribe/complaint with a consent record; a spam complaint stops all non-transactional mail; quiet hours respected by the digest. No marketing sender exists yet (only the preference plumbing)

## Method & tools

Mailpit/GreenMail inspection, curl SSE

## Outputs

- Findings filed: SF-018, SF-019

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-019](Findings/SF-019-inbound-support-mail-trusts-from-header.md) | Inbound support mail trusts the From header: spoofed tickets linked to any account | Low | ⬜ Open |
| [SF-018](Findings/SF-018-reminder-email-subject-carries-action-text.md) | Reminder emails put the action text in the subject | Low | ⬜ Open |

## Summary

**Covered:** all 11 email templates (subjects and parameters), unsubscribe and preference logic, Postfix/OpenDKIM
config, bounce/complaint/support inbound parsing, SSE stream lifecycle, device cleanup.

**Solid:** signed per-category unsubscribe with POST-only effect; VERP-signed bounce/complaint handling; DKIM signing
that fails closed; SSE streams bound to session and revoked live; notification texts that avoid content.

**Open:** SF-018 (copy decision), SF-019 (needs the receiving MTA's authserv-id; pairs with a runbook identity step).
Earlier related findings: SF-007 (factor changes not emailed), SF-014 (security email caps).

**Not done:** live Mailpit inspection of every template in all languages (templates read from `compiled/` instead);
push payload review waits for the sender (I-15.10).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
