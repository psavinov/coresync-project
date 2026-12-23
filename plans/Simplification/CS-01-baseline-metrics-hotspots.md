# CS-01 · Baseline metrics and hotspot map

| Field | Value |
|-------|-------|
| **ID** | CS-01 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P0 · Baseline & safety net |
| **Estimate** | 0.5 d |
| **Depends on** | — |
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

- Done. Step 2/4 are N/A for a measurement task: no SI items; findings are routed to their owner tasks in `metrics/HOTSPOTS.md` and `metrics/SCOPE.md` (vgf template, knip/vulture false positives).

## Objective

Measure before cutting, so every later change is chosen by payoff and the result can be shown as a delta.

## Scope

**In:**

- Backend (Python), frontend (JS/React), scripts, tests, configs

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] LOC per package/folder (cloc), backend and frontend
- [x] Cyclomatic/cognitive complexity per function (radon cc/mi; eslint `complexity` / sonarjs rules), top 30 each side
- [x] Churn × complexity hotspots from git history (files changed most AND most complex)
- [x] Duplication report (jscpd for JS and Python)
- [x] Dead-code candidates (vulture for Python; knip for JS: unused files, exports, deps)
- [x] Import/dependency graph: cycles, god modules with highest fan-in/fan-out (pydeps, madge)
- [x] Build size (SPA bundle per chunk), test-suite runtime, startup time
- [x] Save everything under `Simplification/metrics/baseline/` with tool versions and commands

## Method & tools

cloc, radon, vulture, jscpd, knip, madge, pydeps, source-map-explorer, git log

## Outputs

- `metrics/baseline/` reports
- Hotspot top-20 list linked from README

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| — | Measurement task: no items; see HOTSPOTS.md owners | | | |

## Summary

Baseline at 835b70b in `metrics/baseline/` (`SUMMARY.md` + raw reports, tool versions in `VERSIONS.txt`), reproducible with `metrics/collect.sh` (tools outside the repo).

- Size: backend src 21.4k LOC / tests 15.4k; frontend src 21.8k / tests 10.7k; scripts 6.2k.
- Complexity > 10: backend 124 of 1815 functions (18 above 20); frontend 37 of 2371 (9 above 20).
- Duplication is low: backend 0.17 %, frontend 0.72 %, frontend tests 0.98 %.
- Dead-code candidates (unverified): vulture 418, knip 12 files / 22 exports / 4 deps (lazy routes are false positives). Plus `frontend/vgf/` (~95k vendored lines) referenced by nothing.
- Cycles: backend 1 eager module cycle (`ai.weekly` ↔ `report.weekly`), 210 function-level imports; frontend 2 cycles.
- Build: initial JS 180 KB gzip, CSS 34.6 KB; suites 136 s backend, 33 s frontend.
- Hotspots: `metrics/HOTSPOTS.md` (config.py, MyCoreSync, Header, user_controller, ActionEditor lead).

## Acceptance criteria

- [x] No functional change: no code touched (measurement only)
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
