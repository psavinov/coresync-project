# DS-08 · Space, shape, elevation and motion tokens

| Field | Value |
|-------|-------|
| **ID** | DS-08 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P1 · Tokens |
| **Estimate** | 0.5 d |
| **Depends on** | DS-04 |
| **Related tasks** | I-09.01, I-09.04, I-04.20 |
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

- Done, commit ae9a9ec.

## Objective

Spacing 4…64, radius per component type, hairline-first elevation and motion durations/easing from `Design-System.md` §4.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Elevation levels defined for Night as surface tones (bg → surface → surface-2 → overlay), not only shadows.
- **Mobile + desktop:** Gutters and section spacing per breakpoint (16 / 24 / 32 px); safe-area insets (`env(safe-area-inset-*)`) as tokens for notched phones.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Tokens added/renamed; Bootstrap `$border-radius*`, `$box-shadow*`, `$transition*` follow — _space-8, gutter (16/24/32), containers, safe-area insets, radius sm/md/lg/xl/pill/round, shadows sm/md/lg per §4 + `--cs-ring-strong`, durations fast/base/slow/reveal/loop + easing; Bootstrap radius, shadow, transition and modal variables mirror them_
- [x] Reduced-motion rules cover the new durations — _the existing global `prefers-reduced-motion` rule sets every transition/animation to 0.01 ms; unit test checks it_
- [x] Grid gutters and container max widths (1120 app, 1200 marketing) as tokens — _`--cs-gutter`, `--cs-container-app` 70 rem, `--cs-container-marketing` 75 rem (applied by DS-15)_

## Outputs

- Tokens + Sass mapping

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Space (4–64 px), layout (gutters 16/24/32 px, containers 1120/1200 px, safe-area insets), radius per component type (6/10/12/16/pill), hairline-first elevation (Night: surface tone, no small shadow) and motion (120/200/280 ms, one easing curve) are now tokens. Bootstrap's radius, shadow, transition and modal variables mirror them. Module CSS is lint-guarded against raw radius, shadow and duration values, and the 20 existing ones were converted (template 0.5 s header transitions are now 200–280 ms). Visual suite green; new `shapeTokens.test.js`; CSS 31.9 KB.

## Acceptance criteria

- [x] No component uses a raw px radius/shadow/duration (stylelint) — _stylelint on `*.module.css`: radius, box-shadow and transition/animation durations must come from tokens; 20 raw values converted_
