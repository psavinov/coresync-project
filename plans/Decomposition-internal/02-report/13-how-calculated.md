# I-02.13 · "How is this calculated?" with the user's own numbers

| Field | Value |
|-------|-------|
| **ID** | I-02.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.10 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5, Traceability |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collapsible section rendering formulas and thresholds in plain language
- [x] 2. Per-value "why" using the inputs returned by the engine
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/report/HowCalculated.js`: a `<details>` (collapsed) spanning both report columns at the end. Plain-language score formula with the aligned band and the user's score; the effort basis sentence (`blend` / `planned` / `done` / `goals`, from `metrics.effort_basis`); per value "importance 5 of 17 = 29 %; effort: planned 3 of 21, done 2 of 10 → 14 %" from `by_value.*.inputs`; follow-through "done of expected from … to …"; the rules (top N, stale, due soon, ongoing limit, hide days) from `inputs_summary.rules` with defaults matching `report/rules.py`; algorithm version.
- Every number on the page now has an explanation here (score, follow-through, each value's two bars) or next to it (checklist rows, focus counts, sparkline labels). CSS 33.4 / 35 KB. Tests in `__tests__/report/reportPage.test.js`.

## Value

Users can trust the score because every number explains itself ("Health: importance 5 of 17 = 29 %; effort 3 of 21 = 14 %").

## Acceptance criteria

- [x] Every number on the page has an explanation

