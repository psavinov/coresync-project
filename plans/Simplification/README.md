# Code simplification (no functional change): plan

**Status:** done ([REPORT.md](REPORT.md)) · **Tracker:** [`Simplification.md`](Simplification.md) (generated)

## Why

292 tasks across 15 plans shipped quickly. Each one added its own helpers, patterns and flags; the result works but carries duplication, dead code, parallel ways of doing the same thing and a few very large modules/components. This pass makes the code smaller and more uniform **without changing anything a user, client, operator or integration can observe**.

## Definition of "no functional change"

Identical, before and after:

- HTTP API: routes, methods, status codes, response bodies and headers (incl. error shapes and messages), cookies.
- UI: rendered screens (pixel/DOM diff within tolerance) in light/dark and en/ru/es; keyboard/focus behaviour; URLs.
- Data: DB schema, indexes, stored formats; no data migrations.
- Side effects: emails/push content, SSE events, job schedules and outputs, analytics event names/payloads, log/security-event names.
- Config: env vars and defaults that deployments use (removing an unused one is allowed once proven unused).
- Performance: not worse than baseline (p95 of hot endpoints, bundle size, suite runtime).

A bug found during simplification is **not fixed here**: file it as `Bugs/B-NNN` and pin the current behaviour with a test. Dependency upgrades are not part of this plan.

## Guardrails

1. **Safety net first** (CS-02): characterization tests, API contract replay, visual + i18n baselines, email/job snapshots, all behind one command `make verify-no-change` (≈ 6 min; `VISUAL=1` / `E2E=1` add the Docker suites). Baselines are re-recorded only with `make verify-baseline` after the diff was reviewed as non-functional.
2. **Small, single-purpose commits:** one SI item per commit, `[SI-NNN] <summary>` (CLAUDE.md format). Pure moves/renames in their own commit, separate from logic edits.
3. **Snapshots never updated to make a refactor pass** unless the diff is reviewed and proven non-functional (e.g. a reordered JSON key that no client reads still counts as a change: avoid it).
4. **Converge, don't invent:** refactors move code toward [`CONVENTIONS.md`](CONVENTIONS.md) (CS-03), which also lists what is frozen. No new abstractions with a single user.
5. **Prefer deletion > inlining > merging > extracting > restructuring**, in that order of preference.
6. Don't merge code that only looks alike but changes for different reasons.

## Angles (19 tasks, 6 phases)

| Phase | Tasks | Angle |
|-------|-------|-------|
| **P0 · Baseline & safety net** | CS-01 metrics & hotspots · CS-02 behaviour safety net · CS-03 target conventions | Measure, protect, agree the target |
| **P1 · Remove** | CS-04 dead code & unused things · CS-05 dependencies & tooling | Cheapest wins first |
| **P2 · Backend** | CS-06 structure/layers/cycles · CS-07 duplication · CS-08 complexity · CS-09 jobs & pipelines · CS-10 data access & indexes | |
| **P3 · Frontend** | CS-11 structure/giant components · CS-12 duplication (dialogs, forms, API) · CS-13 state & effects · CS-14 styles & theme · CS-15 i18n catalogues | |
| **P4 · Cross-cutting** | CS-16 tests · CS-17 config/Docker/Makefile/scripts · CS-18 docs & comments | |
| **P5 · Verify & close** | CS-19 verification, metrics delta, report | Prove nothing changed; show what got simpler |

Order: P0 strictly first → P1 → P2 and P3 in parallel → P4 → P5. Estimate ≈ **14.75 dev-days** for analysis plus the P1-priority items; P2/P3-priority items are sized per item.

## Tasks vs items

- **CS-NN task** = one angle/area: scope it, find candidates, prioritise, do the P1 ones, summarise.
- **SI-NNN item** = one concrete, independently committable simplification, in [`Items/`](Items/README.md). Fields:
  - **Kind:** Remove · Inline · Merge · Extract · Restructure · Rename/Move
  - **Priority:** **P1** high payoff, low risk (do in this cycle) · **P2** worthwhile, moderate effort/risk · **P3** nice to have
  - **Risk:** Low (covered by tests, local change) · Medium (several call sites, partial coverage) · High (hotspot, dynamic usage, weak coverage → add characterization tests first or drop)
  - Status ⚪ **Dropped** with a reason is a valid outcome.

## Success metrics (CS-01 baseline → CS-19 after)

Baseline: [`metrics/baseline/SUMMARY.md`](metrics/baseline/SUMMARY.md) · hotspot top 20: [`metrics/HOTSPOTS.md`](metrics/HOTSPOTS.md) · scope and re-run: [`metrics/SCOPE.md`](metrics/SCOPE.md).

LOC (backend/frontend), functions above complexity threshold, duplication %, unused exports/files/deps, import cycles, number of variants per convention (CS-03), bundle size, test-suite runtime, all with zero diff in `make verify-no-change`.

## Workflow

1. Pick the next task (respect **Depends on**); set **Status** 🟨; fill **Resume notes** when pausing.
2. Walk its **Checklist (angles)**; each candidate → copy `_TEMPLATE-item.md` to `Items/SI-NNN-<slug>.md` (next free number) and list it in the task's Items table.
3. Do the item: safety net confirmed → refactor → `make verify-no-change` → commit `[SI-NNN] …`.
4. Tick progress checkboxes; run `python3 plans/Simplification/sync-simplification.py` to rebuild [`Simplification.md`](Simplification.md).
5. CS-19 closes the cycle with `REPORT.md`.

## Layout

```
Simplification/
  README.md                  this plan
  Simplification.md          generated tracker (don't edit)
  sync-simplification.py     rebuilds the tracker
  _TEMPLATE-task.md          new area task
  _TEMPLATE-item.md          new simplification item
  CS-NN-<slug>.md            area tasks (19)
  Items/SI-NNN-<slug>.md     concrete items
  CONVENTIONS.md             target patterns (CS-03)
  metrics/baseline|after/    CS-01 / CS-19 outputs
  REPORT.md                  final report (CS-19)
```
