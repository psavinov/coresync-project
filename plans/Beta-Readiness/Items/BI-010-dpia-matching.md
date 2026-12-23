# BI-010 · DPIA for value-based matching not done

| Field | Value |
|-------|-------|
| **ID** | BI-010 |
| **Type** | Readiness item |
| **Status** | ⬜ Open |
| **Priority** | Must |
| **Area** | Legal · privacy |
| **Found in** | BR-17 |
| **Related tasks** | BR-17, SR-12, E-13.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Not needed for wave 1: Community stays off (docs/beta.md). Needed before wave 2.

## Gap

Matching compares users' values (can reveal religion, health, beliefs: Art. 9 GDPR). The DPIA (E-13.06) hasn't been written; SR-12 left the delta notes for it.

## Proposal

Write the DPIA from SR-12's notes (processing, recipients, mitigations, residual risks) and get it reviewed; then turn the `social` flag on for an opted-in cohort. 1 d + legal review.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [ ] DPIA written and signed off
- [ ] Art. 9 consent flow checked on the beta environment before the flag goes on
