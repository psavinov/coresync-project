# DS-02 · Brand concept and design decisions (owner sign-off)

| Field | Value |
|-------|-------|
| **ID** | DS-02 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P0 · Foundation |
| **Estimate** | 0.25 d |
| **Depends on** | DS-01 |
| **Related tasks** | plans/09 §9.3 |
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

- Decisions taken on the owner's delegation ('take your recommended approach'); recorded in `Design-System.md` §0; owner confirmed D1–D9. Steps 3–4: mock-ups rendered at 375/1280 × light/dark; no product code.

## Objective

Turn `Design-System.md` §1–§3 from a proposal into decisions: concept, palette, typography, hero image, and what stays (logo). Present them to the owner with mock-ups, record the answers.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Every mock-up in Daylight and Night side by side; the owner approves both, not just light.
- **Mobile + desktop:** Mock-ups at 375 and 1280 px; the hero pick is approved in its portrait (mobile) crop too.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Prepare 3 mock-ups (Today, values grid, landing hero) in light and dark with the proposed tokens (static HTML in the plan folder or an artifact), next to today's screenshots — _`mockups/mockup.html` (Today, values grid, landing hero; `?theme=&screen=`), 12 PNGs + `_sheet-desktop.jpg`, `_sheet-mobile.jpg`; today's look is in `audit/before/`_
- [x] Owner decides: concept "Calm core, warm dawn" (or changes), the Core/Dawn/Sync/Ink ramps, Inter-only vs. an extra display face for the landing hero, the hero image (`Hero-Image.md`, recommended #1), uppercase nav removal — _decided D1–D9 on the owner's delegation, confirmed by the owner (`Design-System.md` §0)_
- [x] Confirm the logo stays as is (refresh is `DI-001`, deferred) — _D6_
- [x] Write the decisions into `Design-System.md` ("Decisions" section with date) and update any task whose scope changed — _`Design-System.md` §0; DS-07 (Inter only), DS-14 (surface header), DS-17 (Dawn CTA) follow from them_

## Outputs

- Decision record in `Design-System.md`
- Mock-ups in `Design/mockups/`

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [DI-001](Items/DI-001-logo-refresh.md) | Logo refresh is out of scope | Could | ⚪ Deferred |

## Summary

Decisions D1–D9 recorded in `Design-System.md` §0, taken on the owner's delegation and **confirmed by the owner** (mock-ups in `mockups/`, live sheets in `audit/ds12`, `ds14`, `ds18`). Concept "Calm core, warm dawn", the §2 ramps, Inter only (no display face), both CC0 hero sets rotated per theme (L1/D1 first and fallback), sentence-case nav, logo unchanged, Dawn-filled landing CTA, surface-coloured header (no navy bar), bottom tab bar + FAB on mobile. Mock-ups: Today, values grid and landing at 375/1280 in Daylight and Night.

## Acceptance criteria

- [x] Every open choice in `Design-System.md` and `Hero-Image.md` has a recorded answer
- [x] Later tasks reference the decisions, not the proposal — _via `Design-System.md` §0_
