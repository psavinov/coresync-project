# CS-13 · Frontend state and effects

| Field | Value |
|-------|-------|
| **ID** | CS-13 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P3 · Frontend |
| **Estimate** | 1 d |
| **Depends on** | CS-11 |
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

- Done; nothing pending.

## Objective

Less state, fewer effects: derive what can be derived.

## Scope

**In:**

- Hooks, contexts, components with `useEffect`/`useState`

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Derived state stored in `useState` and synced via effects → compute during render: candidates also run on mount, so moving them changes first-render results (SI-039)
- [x] Effects that react to events → event handlers: same (SI-039)
- [x] Duplicated data fetching for the same resource → shared hook/cache: canvas lists load once in CanvasContext, now through one loader (SI-038); Help/Legal (SI-035)
- [x] `useMemo`/`useCallback` noise without measurable need (keep where referential stability matters): N/A: the ones seen feed effect deps or memoised context values
- [x] Context value objects recreated every render causing wide re-renders (no behaviour change, just fewer renders): N/A: all 6 providers memoise their value
- [x] Timers/listeners/SSE subscriptions without cleanup (if fixing changes behaviour → B-NNN): none in components/hooks (the service-worker `load` listener is a one-time app registration)

## Method & tools

eslint react-hooks, React Profiler

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-038 | Load values, goals and actions in CanvasContext through one loader | P2 | Low | ✅ Done |
| SI-039 | Effects that mirror events or derive state | P3 | Medium | ⚪ Dropped |

## Summary

Grep of `useEffect` → `setState` patterns, providers, timers and listeners. Contexts already memoise their values and every component listener/timer is cleaned up. The three canvas loaders became one (SI-038), pinned first by a characterization test (failure still marks the list loaded, values sorted, loaders referentially stable) that passes on old and new code. Effect → handler/render candidates (ActionEditor end date, MyCoreSync add request, ValueEditor title, reset-before-fetch) also run on mount, so moving them changes first-render results: dropped (SI-039). Metrics: CanvasContext −19 lines; frontend tests +2 (1273 → 1275); no new effects.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
