# SR-25 · Report, risk register, retest and sign-off

| Field | Value |
|-------|-------|
| **ID** | SR-25 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P6 · Verify & close |
| **Estimate** | 0.5 d |
| **Depends on** | SR-24 |
| **Standards** | ASVS L2 delta, ISO 27005-style risk register |
| **Related tasks** | I-13.15 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** the counts and open decisions below are from the sign-off. Current state: 38 fixed, 3 accepted, 3 in progress, 3 open ([tracker](Security-Review.md)).
- Done. Owner accepted all §3 decisions and signed §6. ⚪ recorded: SF-003, SF-013 (review), SF-012. ASVS sheet updated (V6.4.3 ✅; ✅ 139 · 🟨 41 · ❌ 1), threat model LINDDUN rows link SF-035…SF-039.
- Still open with the owner: SF-037 (delete vs unlink), SF-038 (fix vs accept).

## Objective

Turn the review into decisions: what's fixed, what's accepted (and by whom), what's scheduled, and what we re-check regularly.

## Scope

**In:**

- All SR tasks and SF findings

**Out:** see README rules of engagement.

## Review checklist

- [x] Executive summary → `REPORT.md` §1 (scope, method, counts, top risks, posture)
- [x] Every finding has a decision → `REPORT.md` §3 accepted by the owner; each SF file records it (⚪ SF-003, SF-013, SF-012 with rationale + review date; the rest Fix with task). SF-037/SF-038 decided as Fix-or-accept with the option still to pick
- [x] Retest fixed Critical/High/Medium (SF-009, SF-022, SF-024 by their tests, full suite 2065 passed); SR-03 scanners re-run (`make security` + full Bandit: unchanged, `scans/sr25/`); ASVS delta: V6.4.3 → ✅ (sheet edit pending sign-off)
- [x] Update threat model, RoPA, DPIA, privacy policy → threat model updated (`docs/security/threat-model.md` §5); RoPA, DPIA and privacy policy N/A here: they don't exist yet and are tracked as SF-035 / SF-039
- [x] Make recurring → already in the suite: authz matrix test, deletion/export completeness, `make security`/`image-scan`/`zap`; proposals (`make security-full`, CI gate, quarterly checklist) in `REPORT.md` §5
- [x] Owner sign-off recorded → `REPORT.md` §6

## Method & tools

—

## Outputs

- [`REPORT.md`](REPORT.md) (signed off)
- Risk register: `REPORT.md` §3; accepted risks SF-003, SF-013, SF-012 (⚪ in the tracker)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| — | No new findings in SR-25 | | |

## Summary

Signed off. 40 findings: 9 fixed with regression tests, 3 accepted (SF-003, SF-013, SF-012), 28 open
with a decided fix (1 High: SF-039 legal pages, blocks launch; 7 Medium). Application security is strong; the
remaining risk is accountability (legal pages, DPIA/RoPA, breach runbook) and production operations. Next cycle:
quarterly checklist in `REPORT.md` §5.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
