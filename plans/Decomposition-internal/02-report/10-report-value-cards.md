# I-02.10 · Value cards: importance vs effort bars and status chip

| Field | Value |
|-------|-------|
| **ID** | I-02.10 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.09 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Values |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Card per value sorted by importance: two bars (importance share, effort share), status chip (icon + text + colour)
- [x] 2. CTA per status: Add goal / Plan an action / Review importance
- [x] 3. Sparkline placeholder for weekly follow-through (filled when snapshots exist)
- [x] 4. Text alternative for bars
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/report/ValueCards.js` fills the report's second column: one card per value in `metrics.by_value`, by importance (weight desc, then title). Importance and effort shares as labelled bars (percentages are text; bars `aria-hidden`), status chip with icon + text + colour (`aligned` / `needs_attention` → "Needs attention" / `over_invested` → "Over-invested" / `none` → "No goals", reusing `overview.status.*` and `overview.explain.*`), CTA per status (Plan an action / Review importance / Add a goal; none when aligned).
- Sparkline: done check-ins per week for the last 8 weeks, computed client-side from `getActionLogsAPICall` (logs carry `value_id`), as a tiny SVG with the numbers in its accessible name. Snapshots don't store per-value weekly follow-through; a true weekly rate can come with I-02.18 history.
- New contrast pairs: `--cs-success` / `--cs-info` on `--cs-surface-2` (both themes pass). CSS 33.1 / 35 KB. Tests in `__tests__/report/reportPage.test.js`.

## Value

Users see at a glance where effort doesn't match what they say matters, without decoding a number table.

## Acceptance criteria

- [x] Status never relies on colour alone (WCAG 1.4.1)

