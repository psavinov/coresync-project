# SI-039 · Effects that mirror events or derive state

| Field | Value |
|-------|-------|
| **ID** | SI-039 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Restructure |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Frontend · canvas, settings |
| **Found in** | CS-13 (grep useEffect → setState) |
| **Related tasks** | CS-13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-039] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`ActionEditor` clears the end date in an effect when repeat is off; `MyCoreSync` turns `addRequest` into `adding` in an effect; `ValueEditor` copies the picked catalogue title; similar patterns in Compare/ReportHistory/AdminKpis (reset before a fetch).

## Proposed change

None.

## Why it's behaviour-preserving

n/a

## Payoff

n/a

## Decision (only for ⚪ Dropped)

Each one runs on mount as well as on change (e.g. an existing one-off action's stored end date is cleared on open, so re-enabling repeat starts empty; `addRequest` from the route opens an editor on first render). Moving them to handlers or render changes those first-render results, which is behaviour. The fetch effects reset state on purpose (no stale data while loading). Contexts already memoise their values; no timers/listeners without cleanup found.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
