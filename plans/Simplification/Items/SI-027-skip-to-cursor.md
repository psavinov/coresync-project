# SI-027 · Convert the offset-paged lists to cursor pagination

| Field | Value |
|-------|-------|
| **ID** | SI-027 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Merge |
| **Priority** | P3 |
| **Risk** | High |
| **Area** | Backend · data access |
| **Found in** | CS-10 (.skip() scan) |
| **Related tasks** | CS-10, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-027] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`/admin/csp-reports`, `/admin/errors` and the suggestions admin list page with `.skip()`; `devices/service.py` uses `.skip(MAX_PER_USER)` to trim old devices (not pagination).

## Proposed change

Use `util.pagination.paginate`.

## Why it's behaviour-preserving

n/a

## Payoff

One pagination style.

## Decision (only for ⚪ Dropped)

Changes the response shape (`{items,total,limit,offset}` → cursor shape) and query params: a functional API change, out of scope. The parsing duplication was removed in SI-019.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
