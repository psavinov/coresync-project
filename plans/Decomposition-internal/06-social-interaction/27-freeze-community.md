# I-06.27 · Freeze Community until the DPIA and retention say go

| Field | Value |
|-------|-------|
| **ID** | I-06.27 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-06.20 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Exit criteria written in `docs/beta.md`; the flag stays off by default (test)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. Criteria in docs/beta.md (DPIA, D7/D30 retention, 50 WAU, demand, moderation); a fresh-database test proves the flag is off.

## Value

About 3,200 backend lines that wave 1 won't see. No new work until there is a reason for it.

## Acceptance criteria

- [x] A fresh database has Community off
