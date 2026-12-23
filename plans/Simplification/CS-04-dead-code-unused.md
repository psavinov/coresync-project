# CS-04 · Dead code and unused things

| Field | Value |
|-------|-------|
| **ID** | CS-04 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P1 · Remove |
| **Estimate** | 1 d |
| **Depends on** | CS-02 |
| **Related tasks** | plan 14 (flags) |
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

- —

## Objective

The cheapest simplification is deletion. Remove what nothing reaches, with proof that nothing reaches it.

## Scope

**In:**

- Code, routes, components, CSS, i18n keys, feature flags, env vars/config keys, scripts, dependencies, fixtures

**Out:** Data in databases

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [ ] Unused functions/classes/modules (vulture, knip) — confirm with grep, dynamic lookups (getattr, string imports, lazy routes)
- [ ] Routes no client calls: check SPA, mobile API docs, emails links, runbooks, before removal; public/mobile routes stay
- [ ] Feature flags at 100% for long: inline the winning branch, delete the flag (flag key kept as no-op if clients read it)
- [ ] Unused React components, hooks, utils, story/test-only helpers
- [ ] Unused i18n keys in en/ru/es (keys built dynamically need a reviewed allowlist)
- [ ] Unused CSS rules/classes and theme tokens
- [ ] Unused env vars and config options (also in `.env.example`, compose, docs)
- [ ] Stale scripts, one-off migrations already applied everywhere (keep migration history if the runner needs it)
- [ ] Commented-out code, TODOs that reference done tasks
- [ ] Unused dependencies in requirements / package.json

## Method & tools

vulture, knip, i18n key scanner, PurgeCSS (report mode), grep

## Outputs

- SI items filed (kind: Remove)

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-001 | Remove frontend/vgf, the unreferenced vendored template | P1 | Low | ✅ Done |
| SI-002 | Remove unused useQuote and useStableRandom hooks | P1 | Low | ✅ Done |
| SI-003 | Drop export from 13 frontend symbols used only in their own module | P1 | Low | ✅ Done |
| SI-004 | Remove INSIGHTS, CANDIDATES_TTL_SECONDS, blocked_either_way, active_roles | P1 | Low | ✅ Done |
| SI-006 | Remove getGoalSuggestionsAPICall (unused) | P3 | Low | ⚪ Dropped |

## Summary

Removed the unreferenced `frontend/vgf` template (108 files), two unused hooks, four unused backend symbols and un-exported 13 frontend symbols used only internally. `make verify-no-change` green, no snapshot changed. Left: `getGoalSuggestionsAPICall` (pinned by the request baseline, SI-006), vulture routes/validators (false positives), `knownBug`/e2e helpers, quote catalogues (CS-15). CSS, i18n keys and env vars are left to CS-14/15/17.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
