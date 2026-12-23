# DS-07 · Typography v2

| Field | Value |
|-------|-------|
| **ID** | DS-07 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P1 · Tokens |
| **Estimate** | 0.5 d |
| **Depends on** | DS-02 |
| **Related tasks** | I-09.09 |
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

- Done, commit 5c9493a.

## Objective

Apply the type scale and heading style from `Design-System.md` §3; remove uppercase navigation; optional display face if DS-02 approved it.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Text weights checked on dark (light-on-dark reads heavier: body stays 400, no thin weights); antialiasing settings for both.
- **Mobile + desktop:** Responsive scale (§3 / §10): display 3 → 2.25 rem and h1 2.375 → 1.875 rem below 640 px; respects the user's font size and 200 % zoom (WCAG 1.4.4) and 320 px reflow (1.4.10).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Scale tokens (caption…display), heading weight 650 + tracking, line heights — _`--cs-text-xs…display`, `--cs-h1/h2/h3/display` step down below 640 px; headings 650, −0.015em ≥ h3; line heights 1.5 / 1.25 / 1.1; Bootstrap RFS off so sizes are fixed rem_
- [x] Header nav sentence case (no `text-transform: uppercase`), overline style for tiny labels only — _header nav, mobile menu, profile menu, landing hero h1, Get started, section titles; `.cs-overline` (and the sidebar heading) is the only all-caps; unit test guards it_
- [x] `tabular-nums` on scores, counts and report tables — _report already had it; added `table` to the base rule_
- [x] If a display face was approved: self-hosted subset (Latin + Cyrillic), ≤ 25 KB, landing chunk only; font budget check green — _N/A: DS-02 D3 = Inter only_

## Outputs

- `tokens.css`, `base.css`, Header styles

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Type scale v2 in tokens (caption 0.8125 → display 3 rem); h1/h2/display step down below 640 px. Headings are Inter at weight 650 (they were 400) with tighter tracking, and sizes are fixed rem (Bootstrap RFS off). Sentence case everywhere: the uppercase header nav, mobile/profile menus and landing hero are gone, and all-caps survives only as the overline style (test-guarded). Tables use tabular numbers. Visual baselines updated on purpose (landing + report, 24 images); before/after in `audit/ds07/_before-after.jpg`. Layout 375 green; fonts 90.8 KB per page; CSS 31.6 KB.

## Acceptance criteria

- [x] Fonts per page ≤ 120 KB — _90.8 KB_
- [x] Pseudo-locale overflow test green at 375 px — _`npm run test:layout` 6/6_
