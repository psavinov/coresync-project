# DS-19 · UX friction audit and tip catalogue

| Field | Value |
|-------|-------|
| **ID** | DS-19 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P4 · UX and hints |
| **Estimate** | 0.75 d |
| **Depends on** | DS-01 |
| **Related tasks** | I-04.17, I-14 (funnel data), BR-20 |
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

- Done. Steps 3–4: the walk ran on the E2E stack at 375 (touch) and 1280 in both themes, all green; no product tests (audit task). Step 5: docs are `audit/ux-findings.md` + `UX-Hints.md` §6.

## Objective

Find where a first-time user hesitates or fails, fix-first (copy, layout, defaults), and confirm the minimal tip catalogue in `UX-Hints.md` §6.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Walk the core flow once in Night as well; record theme-specific confusion (e.g. low-visibility states).
- **Mobile + desktop:** Walk the core flow on a real phone (or 375 px emulation with touch) and on desktop; record mobile-only friction (reach, keyboard, scrolling).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Walk the core tasks as a new user on mobile and desktop: sign up → onboarding → first value → weight → goal with targets → action with reminder → check-in → report; then returning-user Today; time and note each hesitation — _scripted walk, 4 runs, screenshots + metrics in `audit/ux-walk/`; reminder = 'Notify me' in the action editor_
- [x] Heuristic review (Nielsen 10) per core screen; activation funnel drop-offs from the product dashboard if data exists — _findings F1–F19 in `audit/ux-findings.md` (visibility of status F4/F8, error prevention F11/F13, recognition F17, aesthetic/minimal F3/F9/F14); no funnel data yet (I-14 has no activation funnel)_
- [x] For every finding pick the fix tier: copy (DS-22), disclosure/defaults (DS-23), layout (DS-15), or tip (DS-21); tips only for concepts/invisible interactions — _every row has a tier and an owner task_
- [x] Confirm, cut or add tips in `UX-Hints.md` §6 (max 8); write final copy drafts — _6 tips: cut `values.weight`, `report.alignment`; `today.checkin` → `today.swipe` (touch only)_
- [x] Findings outside the plan → `Items/DI-NNN` — _DI-006, DI-007 (bugs), DI-005 confirmed_

## Outputs

- `audit/ux-findings.md` (plan folder) with tier per finding
- Final tip catalogue

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [DI-005](Items/DI-005-value-importance-default-1.md) | New values default to importance 1 | Should | ⬜ Open |
| [DI-006](Items/DI-006-mobile-menu-open-after-login.md) | Mobile menu stays open after login | Must | ⬜ Open |
| [DI-007](Items/DI-007-cookie-banner-blocks-bottom-actions.md) | Cookie banner covers bottom actions on mobile | Must | ⬜ Open |

## Summary

Scripted a new user's core flow (sign up → onboarding → value → goal + targets → action with reminder → check-in → report → returning Today) at 375 px touch and 1280 px, in Daylight and Night; screenshots, metrics and contact sheets are in `audit/ux-walk/`. `audit/ux-findings.md` lists 19 findings, each with a fix tier and owner. Two are blocking bugs on mobile: the menu stays open after login (DI-006), and the cookie banner covers onboarding Next (DI-007). The rest are layout (no page titles, Next below the fold, many sub-44 px targets), disclosure (insight in the first minute, targets on a hidden tab, empty target levels) and copy. Tip catalogue cut from 8 to 6 (`UX-Hints.md` §6). No code change.

## Acceptance criteria

- [x] Each finding has an owner task or item
- [x] Tip catalogue ≤ 8, each with trigger, anchor and retire event
