# SI-042 · Make knip, vulture and jscpd permanent lint gates

| Field | Value |
|-------|-------|
| **ID** | SI-042 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Restructure |
| **Priority** | P3 |
| **Risk** | Low |
| **Area** | Tooling · lint |
| **Found in** | CS-19 (checklist: keep guards permanent) |
| **Related tasks** | CS-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-042] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

knip, vulture and jscpd run only from `metrics/collect.sh` with tools installed outside the repo (SCOPE.md: no project dependency changes).

## Proposed change

Add them to `make lint` with a knip config (entry = index + lazy routes), a vulture whitelist and a jscpd threshold.

## Why it's behaviour-preserving

Tooling only.

## Payoff

Dead code and new clones caught in CI.

## Decision (only for ⚪ Dropped)

Adds three dev dependencies (not allowed in this plan: dependency changes are out of scope) and needs a hand-kept vulture whitelist of ~400 framework false positives (Flask routes, dramatiq actors, pydantic validators) and a knip config for lazy routes; the noise would make the gate ignored. The complexity ceiling (SI-041) is the guard kept; re-running `collect.sh after` per release covers the rest.

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
