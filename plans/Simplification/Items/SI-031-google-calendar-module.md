# SI-031 · Move the Google Calendar fetch calls out of ActionEditor

| Field | Value |
|-------|-------|
| **ID** | SI-031 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend · canvas |
| **Found in** | CS-12 (CONVENTIONS raw-fetch row) |
| **Related tasks** | CS-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-031] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`canvas/ActionEditor.js` carried two raw `fetch` helpers for the Google Calendar REST API (list calendars, insert event): the only raw `fetch` outside transport code (CONVENTIONS).

## Proposed change

`util/googleCalendar.js` exports `addGoogleCalendarEvent` and `getGoogleCalendars`, moved verbatim. Not under `util/api/`: it's Google's API with the user's OAuth token, not ours, and an extra `*.api.js` module would also add entries to the CS-02 request snapshot.

## Why it's behaviour-preserving

Verbatim move; `actions.test.js` pins both URLs, headers, body and the error path through the global `fetch` mock. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit 3cf28c4.

## Payoff

ActionEditor −43 lines; raw `fetch` only in transport modules.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
