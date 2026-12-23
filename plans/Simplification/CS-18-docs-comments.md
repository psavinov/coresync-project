# CS-18 · Docs and comments

| Field | Value |
|-------|-------|
| **ID** | CS-18 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P4 · Cross-cutting |
| **Estimate** | 0.5 d |
| **Depends on** | CS-06…CS-17 |
| **Related tasks** | — |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Objective

Docs describe the simplified code; comments explain *why*, not *what*.

## Scope

**In:**

- `docs/`, READMEs, module docstrings, inline comments

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Docs referencing removed/renamed code, flags, env vars, scripts
- [x] Comments restating the code → delete; missing *why* on non-obvious code → add
- [x] Duplicate docs on the same topic → one, with links: N/A: none found, README indexes each topic once
- [x] Architecture overview updated with CS-06/CS-11 structure

## Method & tools

grep for removed identifiers, link checker

## Outputs

- SI-040

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-040 | Fix 2 doc references to a missing make target and test file | P1 | Low | ✅ Done |

## Summary

Checked every relative link, backticked repo path and `make` target in the tracked docs against the tree, and grepped docs and READMEs for every identifier removed or renamed by CS-04…CS-17 (vgf, dateUtil, useQuote, useStableRandom, usehooks, the `_dump`/`_now` copies, `LoadingOverlay`). Only two references were stale (SI-040). The new helpers' comments from CS-07…CS-13 already state *why* (cycle, transport, first-load semantics) and restate nothing, so none were touched. Architecture overview: the README layout table points at packages, not files, so the CS-06/CS-11 structure needed no edit; `CONVENTIONS.md` already records the outcomes. No code metrics change (docs only).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
