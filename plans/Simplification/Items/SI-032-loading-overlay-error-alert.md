# SI-032 · Share LoadingOverlay and DismissibleError (5 copies each)

| Field | Value |
|-------|-------|
| **ID** | SI-032 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend · canvas editors, auth, settings |
| **Found in** | CS-12 (jscpd editor clones + grep) |
| **Related tasks** | CS-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-032] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

The busy overlay (`div.spinner-overlay > Spinner.loading-spinner > span.visually-hidden`) was copied in the 3 editors, Signup and Settings; the dismissible error (`Alert danger dismissible > Icon frown me-2 + <b>`) in the 3 editors, Signup and Login.

## Proposed change

`components/common/LoadingOverlay.js` and `components/common/DismissibleError.js`; call sites keep their own condition (`{loading && <LoadingOverlay />}`). Settings' error alert (icon `me-2 mb-2`) and its success alert stay inline: different markup.

## Why it's behaviour-preserving

Same elements, classes, roles and text (`common:app.loading` via `useTranslation('common')`, a preloaded namespace, so no new suspense). 3 editors' and auth dialogs' tests query these by role/text. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit c120aba.

## Payoff

6 files −52 lines net, +25 in the 2 new ones; frontend jscpd clones 14 → 9 together with SI-034/035/038.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
