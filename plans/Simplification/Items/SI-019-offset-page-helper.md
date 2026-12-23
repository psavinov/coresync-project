# SI-019 · Parse limit/offset of 3 offset-paged admin lists with one helper

| Field | Value |
|-------|-------|
| **ID** | SI-019 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Backend · admin controllers |
| **Found in** | CS-07 (jscpd clone csp_report/error controllers) + CS-10 (.skip() scan) |
| **Related tasks** | CS-10, CS-07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-019] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`/admin/csp-reports`, `/admin/errors` and the suggestions admin list each had the same try/except parsing `limit` (clamped) and `offset`/`skip`, any bad value → (50, 0).

## Proposed change

`util.pagination.offset_page(maximum, offset_param="offset")` returning `(limit, offset)`, next to `page_limit`.

## Why it's behaviour-preserving

Same clamps, defaults and fallback (one bad value resets both). Pinned first by a new endpoint test (`test_error_tracking.py::test_admin_list_paging_arguments`, 6 cases, passes on the old and new code) plus a unit test of the helper incl. the `skip` name. Response shapes unchanged. Gate green. Commit 241607e.

## Payoff

3 × 5 lines → 1 call each; the behaviour now has a test.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
