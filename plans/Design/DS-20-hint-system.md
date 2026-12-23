# DS-20 · Hint system: storage, API, component and settings

| Field | Value |
|-------|-------|
| **ID** | DS-20 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P4 · UX and hints |
| **Estimate** | 1.25 d |
| **Depends on** | DS-09, DS-19 |
| **Related tasks** | I-14 (analytics), BR-17, SR-08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit 6a03d67. Decisions: (1) `reset` also turns tips back on ("show all tips again" implies on). (2) Banner slot priority survey > review prompt > Today insight > install; critical banners (email undeliverable, staff MFA, offline) stay outside the budget. (3) Retire-by-doing stores the id in the same `dismissed` list (one list, one API). (4) The B-066 permanent swipe text is replaced by the `today.swipe` tip as the catalogue says, so with tips off there's no swipe text (buttons stay). (5) Screenshot builds (visual, audit) set VITE_HINTS=off so snapshots don't depend on the 2 s timer; functional E2E keeps tips on. (6) A tip may sit inside the dialog it explains (goal editor): only dialogs that don't contain the tip block it. (7) Callout on a surface card with a Core stripe (tinted background made the tinted Got it button disappear). Gallery 'hints' section + baselines. Initial JS headroom 64.0 → 61.5 KB.

## Objective

Build the T2 tip mechanism from `UX-Hints.md` §4–§5: per-account dismissals, global off switch, reset, budgets, auto-retire, accessible callout.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** `<Hint>` callout styled for both themes; visible in forced-colours.
- **Mobile + desktop:** On mobile the callout renders inline below its anchor (never a floating popover off-screen), never under the bottom tab bar, FAB or keyboard; dismiss target ≥ 44 px.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Wire the dismissible `<Notice>` banners from DS-13 (install, micro-survey, Today insight / review prompt) into the hint budget, so at most one non-critical banner shows at a time (critical ones: email undeliverable, staff MFA, offline) — _useBannerSlot on InstallPrompt, MicroSurvey, Today review prompt and insight; tips wait while one is up_
- [x] Backend: `ui_hints {off, dismissed[]}` on the user (closed enum, ≤ 50), `PUT /api/v1/users/<user_id>/ui-hints` (`dismiss`, `off`, `reset`), validation, rate limit, OpenAPI, included in export and erased with the account; tests — _util/ui_hints.py (closed enum, cap 50), PUT /api/v1/users/<id>/ui-hints, rate limit `ui_hints` 30/min (metrics list + catalogue doc), user JSON `ui_hints`, export via account.json, erased with the user document; test_ui_hints.py (9)_
- [x] SPA: `src/hints/registry.js` (ids, triggers, anchors, copy keys, retire events), `useHints()` store (optimistic, anonymous → `localStorage`, merged on login), `<Hint>` callout component — _hints/registry.js, rules.js, HintsProvider.js (useHints, useHint, useBannerSlot, useVisitCount), Hint.js (+ HintCallout); anonymous → localStorage, merged on sign-in_
- [x] Rules enforced and unit-tested: 1 per screen, 2 per session, not over dialogs/onboarding/banners, 2 s delay, auto-retire on action, retire after 3 ignored sessions — _rules.js table test + provider tests (hints.test.js, 17)_
- [x] Settings › Appearance: "Show tips" switch and "Show all tips again" — _'Show tips' switch + 'Show all tips again' (with status text); settings.tips tip after 3 dismissals_
- [x] Analytics events `hint_shown|dismissed|done`, `hints_turned_off` with id only, consent-gated — _hint_shown / hint_dismissed / hint_done (hint id only) and hints_turned_off in events.json (both copies), through the consented client_
- [x] Test keeps backend enum and SPA registry equal — _test_ui_hints.py::test_the_spa_registry_lists_the_same_ids (+ analytics enum)_

## Outputs

- Backend field + endpoint
- `src/hints/*`, settings controls

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

The T2 tip system is in place end to end. Backend: `ui_hints {off, dismissed[]}` on the user, `PUT /ui-hints` (dismiss / off / reset) with a closed enum, rate limit, export and erasure. SPA: a registry of 6 tips with pure, tested rules (1 per screen, 2 per session, 2 s delay, not over dialogs or banners, retire after 3 ignored sessions or when the user does the thing). A provider keeps optimistic state; anonymous dismissals merge on sign-in. The accessible in-place `<Hint>` callout: role=note, Esc = Got it, never takes focus. Non-critical banners now share one slot. Settings › Appearance has 'Show tips' and 'Show all tips again'. E2E covers keyboard, Esc, cross-device dismissal and turning tips off.

## Acceptance criteria

- [x] Dismissed tip never reappears on another device for the same account — _hints.spec.js (second browser context)_
- [x] Turning tips off hides every T2 tip immediately — _hints.test.js + hints.spec.js_
- [x] Keyboard/screen-reader E2E for a tip: reachable, Esc dismisses, focus not stolen — _hints.spec.js_
