# RI-005 · Share one saved report read-only (coach, partner, therapist)

| Field | Value |
|-------|-------|
| **ID** | RI-005 |
| **Type** | Report item |
| **Status** | ⬜ Open |
| **Priority** | Could |
| **Area** | Sharing |
| **Found in** | RP-01 |
| **Related tasks** | RP-01, RP-05, plan 02 §2.2, plan 06, BR-17, SR-12, SR-23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [ ] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [ ] 2. Done (code, document or decision)
- [ ] 3. Verified (test, or in the running app)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Not one of the five on purpose: it is the only idea here that opens personal data to someone outside the account. Needs an owner decision and a privacy/security review before any design.

## Gap

Plan 02 §2.2 keeps "being able to export or share a report (with a coach, partner or therapist)" as something the report should do. Today the only way is "Save as PDF" through the browser's print dialog (`ReportPage.print`); the compare URL (`?a=&b=`) looks shareable but only works for the signed-in owner. There is no link, no recipient, no expiry.

## Proposal

Once RP-01 gives saved reports a page: "Share this report" creates a link to **one snapshot** (never the live report), read-only, with a random 128-bit token, an expiry (7 days by default, 30 at most), a visible list of active links with one-tap revoke, and a choice of what's included (scores and values by default; goal titles and check-in details opt-in). The shared page is static, has no navigation into the account, is `noindex`, isn't cached by shared caches, and logs opens as a count only. A second, lighter option: download the recap's first card as an image with nothing but the score and value names (RP-05).

Before building: DPIA note (values and goals can reveal health, religion, relationships: special-category data in practice), threat-model line for the public unauthenticated read endpoint, rate limiting, and a decision whether the social module's contacts (plan 06) should be the only possible recipients instead of an open link. ≈ 3 d after the decision.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] Owner decision recorded: open link, contacts only, image only, or not at all
- [ ] If built: a revoked or expired link shows nothing; nothing but the chosen snapshot is reachable from it; reviewed under SR-12/SR-23
