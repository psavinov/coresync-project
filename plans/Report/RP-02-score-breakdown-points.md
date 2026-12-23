# RP-02 · Score breakdown: where the points go, and which value moved the score

| Field | Value |
|-------|-------|
| **ID** | RP-02 |
| **Type** | Report feature |
| **Status** | 🟨 In progress |
| **Phase** | P2 · Understand the score |
| **Estimate** | 2 d |
| **Depends on** | — (the comparison part lands in RP-01's compare view when that exists) |
| **Related tasks** | I-02.06, I-02.13, I-02.24, I-16.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Scope confirmed against the code (what exists, what changes) and the open items it depends on
- [x] 2. Backend implemented (engine/store/API) with unit tests; OpenAPI and `schema.d.ts` regenerated
- [x] 3. Frontend implemented, localized (en, es, ru), with vitest and axe checks
- [ ] 4. Verified in the running app: light + dark × 375 / 768 / 1280 px, keyboard and screen reader, print
- [x] 5. E2E and testplan (`testplans/10-report-and-review.md`) updated, help text updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Implemented with RI-001; testplan REP-011 updated, REP-044/045 added, Playwright REP-044 written (not
  run). Step 4 open: owner's manual check on :8080.
- Kept simple: rounding only in the frontend (`report/scorePoints.js`, largest remainder); reasons stay one list
  below the waterfall, and each waterfall step carries its own events (goals achieved/added/removed, targets, importance
  from → to) computed from the two snapshots, so no change-log lookup per value is needed.
- The AI "Explain" prompt doesn't get the points yet → RI-006 (template bump + evals).

## Why (what's there today)

- The headline is one number ("72/100") and a dial. Why it's 72 and not 100 is only answered by "How is this calculated?", a collapsed panel of formulas at the very bottom (`HowCalculated.js`).
- "Why it changed" (`compare.explain`) lists *events* (targets added, goals achieved, importance changed), not *effect*. It can't say which of them moved the score, or by how much. One of its sentences is misleading when things got worse (see RI-001).
- The score is exactly decomposable and nothing uses that: `A = 100 · (1 − ½ Σ|I_v − E_v|)` (`engine.alignment_score`), so **each value costs `50 · |I_v − E_v|` points** and the costs add up to `100 − A`. The same holds between two snapshots: the change in a value's cost is its exact contribution to the score change.

## Proposal

1. **"Where your points go"** in the summary card, right under the score: one horizontal bar of 100 points, the kept part plus one segment per value that costs points, in the value's colour, largest first, each labelled in words:
   *"72 of 100. Health costs 14 points (too little effort), Career 9 (more effort than its importance), Friends 5."*
   Values costing less than a point are grouped as "others". Tapping a segment scrolls to that value's card. A value in the aligned band is shown as "on track", not as a cost.
2. **Value cards show their points**: "−14 points" next to the status chip, so the list can be read as a ranking of what to fix first.
3. **"What moved the score"** between two reports (the latest two on the report page; any pair in compare): a waterfall from the old score to the new one with one step per value, e.g. *"64 → 72: Health +9, Career +2, Friends −3"*. The existing event reasons are attached to the value they belong to ("Health +9: you planned 3 more actions and added targets to 2 goals") instead of standing in one flat list.
4. **Honest rounding**: per-value points are shown rounded, but the sentence always adds up to the displayed score (largest-remainder rounding), because a breakdown that sums to 71 under a 72 destroys trust.

Backend: `engine.compute` adds `points_lost` (float) and `direction` (`under` / `over`) per value; `compare.diff` adds `points` (from, to, delta) per value and for values that exist on one side only; `explain()` gains `value_id` on reasons that belong to one value. `rules.ALGORITHM_VERSION` stays 2.0: no number changes meaning, snapshots get the new fields from stored shares (computed on read for old ones).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Property test: Σ `points_lost` = 100 − unrounded score for random inputs (hypothesis); Σ per-value deltas = score delta between two snapshots, including values added (from 0)
- [x] No values, no goals, `alignment = null` → no bar, the existing "no score yet" text
- [x] Old snapshots without `points_lost`: derived from `by_value` importance/effort at read time (`engine.with_points`, used by detail and diff; the list doesn't need points)
- [x] Rounding done only in one place (frontend `largestRemainder`); vitest property test over random parts
- [x] Bar and waterfall: CSS bars (simpler than SVG), value colours through `valueColorVars`, over-investment striped, the list under each says it all in words (no separate table needed), prints
- [x] Wording reviewed against DS-22 voice: "Where the points go", "<n> points (less/more effort than its importance)", no "costs" in the UI; values on track grouped, not listed as costs
- [x] Help article `report-score.md` updated (en, es, ru). N/A: link from "How is this calculated?" to the bar (both are on the same card stack; kept the panel as is)
- [ ] The AI "Explain" prompt receives the points → RI-006
- [x] RI-001 fixed in the same change (check-ins reason uses the difference)

## Outputs

- `points_lost` / `direction` in the report payload and snapshot diff; reasons grouped by value
- Points bar (summary card), points on value cards, waterfall (report page and compare)
- Tests: engine property tests, compare tests, vitest for rounding and both charts, visual baselines

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [RI-001](Items/RI-001-check-ins-reason-uses-total.md) | "Why it changed" reports the check-in total, not the change | Should | ✅ Done |
| [RI-006](Items/RI-006-ai-explain-gets-points.md) | The AI "Explain" text doesn't get the points per value | Could | ⬜ Open |

## Summary

The summary card shows "Where the points go" (100-point bar + list, largest first, values on track grouped), value
cards show "−n points", and "What moved the score" (latest two on the report, any pair on compare) is a waterfall per
value with its events; rounding adds up exactly (largest remainder). Backend: `points_lost` / `direction` per value
(engine, and on read for old snapshots), `diff()` per-value `points`, `weight`, `events`; `/reports/why` returns
`alignment` + `by_value`. RI-001: `CHECK_INS_CHANGED {from, to, days}`, reasons ordered score → status → events.

## Acceptance criteria

- [ ] A user can say which value costs them the most points without opening "How is this calculated?"
- [ ] The breakdown always adds up to the score shown; the waterfall always adds up to the change shown
- [ ] Between two reports, each step of the waterfall names the value and, where the change log knows it, what the user did
