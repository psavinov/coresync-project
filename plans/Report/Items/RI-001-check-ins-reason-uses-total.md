# RI-001 · "Why it changed" reports the check-in total, not the change

| Field | Value |
|-------|-------|
| **ID** | RI-001 |
| **Type** | Report item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | Compare |
| **Found in** | RP-02 |
| **Related tasks** | RP-02, I-02.24 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [x] 2. Done (code, document or decision)
- [x] 3. Verified (test, or in the running app)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found by reading the code; not reproduced in the running app yet.
- Fixed with RP-02. `CHECK_INS_CHANGED {from, to, days}` (left out when both are 0); en/es/ru "more /
  fewer / the same as before"; `CHECK_INS_DONE` strings kept for cached bundles. Reasons now come score → value
  status changes → events. Tests: `test_check_ins_reason_reports_the_change_ri_001` (more/fewer/same/none),
  vitest `scorePoints.test.js`. Testplan REP-045.

## Gap

`report/compare.py` `explain()` adds the reason `CHECK_INS_DONE` whenever the newer snapshot has any done check-ins, with `count` = the newer snapshot's 28-day total (`d["check_ins_done"]["to"]`), not the difference to the older one. The sentence ("You completed 12 actions in the last 28 days.", `report.json` `why.check_ins_done`) then stands under "Why it changed" as a reason for the change even when the user did fewer check-ins than before and the score fell. Two snapshots a day apart also share 27 of their 28 days, so the same check-ins are offered as the reason again and again.

Smaller, same function: the reasons come in a fixed order (targets, check-ins, goals achieved, …), not by how much each one mattered, although the docstring calls them "ranked".

## Proposal

Report the change: `CHECK_INS_CHANGED {from, to, days}` with wording for more, fewer and the same ("You completed 12 actions in 28 days, 5 more than before"); leave it out when both are 0. Order the reasons by effect once RP-02 gives per-value points (until then: score, status changes, then events). Keep the old code translatable for one release (cached SPA bundles). ≈ 0.25 d, done inside RP-02.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [x] With fewer check-ins in the newer report the sentence says "fewer", and it isn't shown when nothing was done in either
- [x] Unit tests for more / fewer / same / none; en, es, ru strings
