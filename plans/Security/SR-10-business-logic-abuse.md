# SR-10 · Business logic and abuse cases

| Field | Value |
|-------|-------|
| **ID** | SR-10 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P2 · Application surface |
| **Estimate** | 0.5 d |
| **Depends on** | SR-02, SR-06 |
| **Standards** | ASVS V2.3–V2.4 (business logic, anti-automation) |
| **Related tasks** | plans 06, 07, 10, 14 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-005, SF-007, SF-008, SF-011, SF-014; accepted: SF-013; open: SF-015.
- Done. SF-013, SF-014, SF-015 filed (open; each needs a behaviour change or an owner decision).

## Objective

Walk the top abuse cases from SR-02 end to end: features used exactly as built, but for harm or gain.

## Scope

**In:**

- Quotas, limits, invitations/referrals, plan upgrades/downgrades, trials, social actions, AI usage, exports, support

**Out:** see README rules of engagement.

## Review checklist

- [x] Race conditions: double-spend on credits/trials, parallel invites, concurrent role/plan changes (send N parallel requests) → counter quotas (`rbac/usage.consume`: AI per day, invites per week, match pages) are a single conditional upsert, atomic; idempotency keys on creates; invite accept/decline are conditional updates on `status: pending`. **Count-then-insert limits (`values.max`, `social.max_contacts`) overrun: 9/10 + 8 parallel creates → 17 values → SF-013**. No credits/trials/billing yet (plan 10); role grants are staff-only and audited
- [x] Limit bypass by role/plan via direct API, older API version or batch endpoint → limits enforced server-side in the views, so legacy aliases share them; batch actions validate every item; import commit checks `values.max` room (`data_import/service.py:113-129`); restore re-checks `values.max`; paid features gated by `requires_feature` (matrix in SR-06)
- [x] Spam/abuse: mass messaging, invite flooding, notification bombing of a victim, sign-up farming despite ALTCHA → invites: weekly per-user quota + cooldowns + 30/h per IP, silent decline; messages: contacts only, 20/min per IP, content + spam filter; reports: 20/h; sign-up: ALTCHA + 5/min per IP + disposable-domain list. **Security emails: email-change confirmations go to any address without a limit (with the sender's free-text name), reset emails limited per IP only → SF-014 (Medium)**
- [x] Workflow skipping: completing steps out of order (verification, onboarding consent, age gate) → sign-up needs `agreed_with_terms`, DOB ≥ 16 (`may_use_app`), ALTCHA; social needs verified email, 18+, account ≥ 7 days, ≥ N values and matching consent, checked on opt-in and again by every matching run (`social/eligibility.check`, fails closed on a missing DOB); email change only via the confirmation link. DOB stays self-declared and editable (`UserUpdate.date_of_birth`, no `DOB` validator on PATCH): accepted, age gates fail closed and re-check each run
- [x] Self-referential tricks: matching/inviting oneself, reporting to get someone auto-hidden → refs resolving to oneself refused (`invites.py:107`, `social/controller.py:93`); candidates exclude self; a report auto-hides only the pair (reporter ↔ target), and auto-suspension needs 3 *independent* social-eligible reporters within 30 days (`social/reports.py`), each of whom must have been shown the target; moderators review
- [x] Account deletion/reactivation abuse (escape bans, reset trials) → erasure is immediate and complete; **a suspended/blocked user can delete, re-register with the same email and lose every sanction and block → SF-015 (Low, owner decision)**; no trials exist yet; usage counters reset with the account but free plans have no AI quota and paid plans need payment
- [x] Cost abuse: AI calls, email sends, exports used as an amplifier → AI: kill switch + per-user daily quota (atomic) + 30/min per IP + 24 h cache, refunded on non-fresh answers; export 3/h; import 20/h; webhooks test/redeliver limited and feature-gated; email sends: see SF-014

## Method & tools

Turbo-Intruder-like parallel scripts, manual walkthrough

## Outputs

- Abuse-case results table: Summary below
- Findings filed: SF-013, SF-014, SF-015

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-014](Findings/SF-014-security-emails-no-recipient-cap.md) | Security emails have no per-account cap (email-change to any address, reset per IP only) | Medium | ⬜ Open |
| [SF-013](Findings/SF-013-plan-limit-count-then-insert-race.md) | Count-then-insert plan limits overrun with parallel requests | Low | ⬜ Open |
| [SF-015](Findings/SF-015-delete-reregister-escapes-suspension-blocks.md) | Delete + re-sign-up escapes social suspension and blocks | Low | ⬜ Open |

## Summary

**Abuse cases (threat model §6 and this checklist)**

| Abuse case | Result | Evidence |
|---|---|---|
| #1 IDOR on `/users/<id>` / social objects | ✔ blocked | SR-06 matrix test, owner filters, per-viewer refs |
| #2 Takeover → email/MFA change | ✔ re-auth + link; factor-change mail gap already SF-007 | SR-04 |
| #3 Staff takeover → bulk read | ✔ MFA + 15 min + audit on every call; SF-005 open | SR-06 |
| #4 SSRF via webhooks | ⚠ global-address check; rebinding window | SF-011 (SR-07) |
| #5 Stored XSS stealing in-memory tokens | ✔ no rich text, strict CSP | SR-07, SR-09 |
| #6 De-anonymising cards / harassment via invites, chat | ✔ refs, aliases, coarse city, silent decline, block/report; ⚠ evasion by re-registration | SF-015; depth in SR-12 |
| Plan limit overrun by parallel requests | ⚠ values, contacts | SF-013 |
| Mail bombing / phishing via our sender | ⚠ email change, reset | SF-014 |
| Sign-up farming | ✔ ALTCHA, IP limit, disposable list, 7-day social delay | — |
| Auto-suspend a rival with sock puppets | ✔ needs 3 independent eligible reporters who were shown the target | `social/reports.py` |
| AI cost amplification | ✔ quota, kill switch, cache | `ai/access.py` |

**Solid:** atomic counters for every metered quota, layered social eligibility, silent refusals that don't reveal
blocks or declines.

**Open:** SF-014 (Medium) should be fixed before launch together with SF-008 (one per-user limit on the email-change
branch); SF-013 and SF-015 are backlog / owner decisions.

**Not done:** load-style parallel testing against the running stack (rules of engagement; SR-24 may repeat the
SF-013 PoC on staging).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
