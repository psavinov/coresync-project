# RI-006 · The AI "Explain" text doesn't get the points per value

| Field | Value |
|-------|-------|
| **ID** | RI-006 |
| **Type** | Report item |
| **Status** | ⬜ Open |
| **Priority** | Could |
| **Area** | UI |
| **Found in** | RP-02 |
| **Related tasks** | RP-02, I-16.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [ ] 2. Done (code, document or decision)
- [ ] 3. Verified (test, or in the running app)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Gap

RP-02 shows each value's points ("Health: 15 points, less effort than its importance"). The AI "Explain" draft on a
value card (`ai/context.py` → `report_explanation.v1.json`) gets importance/effort percentages but not the points,
so its wording can disagree with the bar (e.g. calling a 3-point gap "a big gap").

## Proposal

Add `points_lost` (rounded) per value to the explanation context, mention it in a `report_explanation.v2` template
("use the points as given; don't compute your own"), re-run the AI evals, keep v1 for cached results. ≈ 0.25 d.
Left out of RP-02 to keep that change free of prompt/eval churn.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] The Explain text for a value quotes the same points as the bar, or none
- [ ] Evals pass with the new template version
