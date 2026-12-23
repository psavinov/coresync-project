# CS-03 · Target conventions: one way to do each common thing

| Field | Value |
|-------|-------|
| **ID** | CS-03 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P0 · Baseline & safety net |
| **Estimate** | 0.5 d |
| **Depends on** | CS-01 |
| **Related tasks** | plans 01, 04, 09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

- Done. `CONVENTIONS.md` written from counted variants (scripts in the task summary). Steps 2/4: this task files no SI items itself; each migration row names the task that will file and do it (CS-06/07/09/10/11/12/13/14/15/17). Owner review of the frozen list and the winners is welcome before CS-06+ start; no code changed.

## Objective

Simplification converges only if there's an agreed target. Decide the canonical pattern for each recurring concern before touching code.

## Scope

**In:**

- Recurring concerns across backend and frontend

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Backend: request validation, error responses, auth/role decorators, pagination, serialization, Mongo access, config access, logging, background jobs (already uniform except 8× `_dump`, 6× `_now`, 4× `.skip()`, legacy `controller/` layout, 210 function-level imports)
- [x] Frontend: API calls and error handling, data-fetching hooks, forms, dialogs, loading/empty/error states, i18n usage, styling (main splits: typed vs untyped API modules 5/14, callback vs promise callers 113/39, 2 raw `<Modal show>`, 38 inline styles, `useTranslation()` vs `('ns')` 45/84)
- [x] Naming and folder conventions; where shared helpers live
- [x] For each: list current variants (count), pick the winner, note migration cost
- [x] Write `Simplification/CONVENTIONS.md` (short; links to the canonical example file)
- [x] Agree what is explicitly *not* changed: "Not changed by this plan (frozen)" section (API incl. key order and error codes, DB, SPA URLs, storage keys, i18n keys referenced outside the SPA, analytics/security/job names, schedules, env vars, email templates)

## Method & tools

grep/Semgrep to count variants

## Outputs

- `CONVENTIONS.md`

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| — | Conventions task: migrations are filed by the owner task named in each CONVENTIONS.md row | | | |

## Summary

`CONVENTIONS.md`: a frozen list (what this plan never changes), 14 backend and 10 frontend concerns with the canonical pattern, an example file, counted variants, migration cost and the owner task, plus naming and helper locations. Winners are the majority patterns; the code is already uniform in routing, errors, decorators, jobs and contexts.

Biggest convergence targets found: API modules typed vs untyped (5/14) and callback vs promise callers (CS-12); 8 identical `_dump` helpers and 6 private `_now()` copies (CS-07); 210 function-level imports and the legacy `controller/` layout (CS-06, P3); 38 static inline styles (CS-14). Deliberately left: optional-body parsing (`or {}`), `…APICall` names, loading/empty states (visual change risk).

## Acceptance criteria

- [x] No functional change: documentation only
- [x] Every candidate is routed to its owner task in CONVENTIONS.md (items filed there)
- [x] Area metrics not worse than baseline on any axis (no code changed)
