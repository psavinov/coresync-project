# CS-12 · Frontend duplication: dialogs, forms, API calls, UI states

| Field | Value |
|-------|-------|
| **ID** | CS-12 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P3 · Frontend |
| **Estimate** | 1 d |
| **Depends on** | CS-11 |
| **Related tasks** | B-033, B-036 |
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

- Done; nothing pending. SI-036 done in the CS-19 wrap-up (14 commits, b12ca42…07b6528).

## Objective

One dialog shell, one form pattern, one API client, one way to show loading/empty/error.

## Scope

**In:**

- Dialogs, forms, buttons, API helpers, error toasts, loading/empty states

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Dialogs not using `DialogShell` → migrate (focus behaviour identical; B-033 tests stay green): the 2 `<Modal show>` stay as documented exceptions (SI-037)
- [x] Form handling variants → one hook/pattern: consent switches merged (SI-034); auth forms stay (SI-037)
- [x] Ad-hoc `fetch` vs API helper → one client with uniform error handling: Google Calendar fetch moved to `util/googleCalendar.js` (SI-031); untyped `request()` modules → SI-036 (P2, open)
- [x] Repeated loading/empty/error markup → shared components: LoadingOverlay + DismissibleError (SI-032); Help/Legal loader (SI-035)
- [x] Duplicated formatting helpers (dates, numbers, names) → one module, locale-aware: one date module (SI-033); the 4 inline `Intl` formatters differ in output (SI-037)
- [x] Design-system bypasses (raw buttons/inputs with copied styles): raw inputs are file/range/colour or auth inputs pinned by visual/a11y baselines (CONVENTIONS forms row); nothing to merge without a DOM change

## Method & tools

jscpd, grep, Playwright visual diff

## Outputs

- SI items filed (kind: Merge / Extract)

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-031 | Move the Google Calendar fetch calls out of ActionEditor | P1 | Low | ✅ Done |
| SI-032 | Share LoadingOverlay and DismissibleError (5 copies each) | P1 | Low | ✅ Done |
| SI-033 | Fold util/dateUtil.js into util/dates.js | P2 | Low | ✅ Done |
| SI-034 | Share the save-at-once consent switch of Privacy and AI settings | P2 | Low | ✅ Done |
| SI-035 | Load the Help and Legal build-time pages through one hook | P2 | Low | ✅ Done |
| SI-036 | Convert the 14 untyped API modules to the typed apiCall | P2 | Medium | ✅ Done |
| SI-037 | Remaining dialog, form and formatter variants | P3 | Medium | ⚪ Dropped |

## Summary

jscpd (CS-01 settings) plus grep over dialogs, forms, fetch, loading/error markup and formatters. Done: the last raw `fetch` outside transport code moved out of ActionEditor (SI-031); the busy overlay and dismissible error, 5 copies each, became `components/common` components with identical markup (SI-032); one date module (SI-033); the consent switch (SI-034) and the build-time page loader (SI-035) shared. The 14 untyped API modules: converted in the CS-19 wrap-up (SI-036, one commit per module, request snapshot unchanged). Dropped: the 2 modal exceptions, auth forms, inline formatters and editor footers (SI-037: each would change DOM, focus or output). Metrics (6db568c → 5178838, jscpd ≥ 60 tokens, frontend src): clones 14 → 9, duplicated lines 137 → 85 (0.72 % → 0.45 %). Left: editor header/footer and CanvasContext `update*` look-alikes (SI-038 note), Header/landing CSS, Discover/Invites and Compare fragments (small, different reasons to change). Initial JS 180.2 → 179.8 KB gzip, CSS unchanged.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
