# SI-014 · Replace 9 private JSON success helpers with one util.http.dumps

| Field | Value |
|-------|-------|
| **ID** | SI-014 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Backend · controllers |
| **Found in** | CS-07 (CONVENTIONS JSON-responses row + grep) |
| **Related tasks** | CS-07, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-014] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

8 byte-identical `_dump(payload, status=200)` in `rbac/admin_controller.py`, `flags/admin_controller.py`, `experiments/controller.py`, `controller/jobs_admin_controller.py`, `support/admin_controller.py`, `social/moderation_controller.py`, `suggestions/admin_controller.py`, `webhooks/controller.py`, plus `dumps(data)` in `controller/error_controller.py` (same, without status).

## Proposed change

One `util.http.dumps(payload, status=200)` returning `(json.dumps(payload, default=custom_json_util), status)`; the copies and their `json`/`custom_json_util` imports removed. Moves toward CONVENTIONS (JSON success responses).

## Why it's behaviour-preserving

Same expression, same default serializer. error_controller returned a bare string, now `(str, 200)`: `@returns_json` turns both into the same Response (status 200, same content type). No dynamic references to `_dump` in tests. Backend suites (both path modes), OpenAPI document and API types unchanged; full `make verify-no-change` green. Commit 68b986a.

## Payoff

−40 lines net, 9 copies → 1; new admin controllers import it instead of copying.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
