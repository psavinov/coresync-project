# DS-12 · Cards, chips, value stripe and progress

| Field | Value |
|-------|-------|
| **ID** | DS-12 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 1.25 d |
| **Depends on** | DS-06, DS-08, DS-09 |
| **Related tasks** | I-04.07, I-04.08, I-04.09, I-04.15, plans/02 |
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

- Done, commit 62c2853. Decisions: (1) stripe = one token `--cs-stripe` (4 px) on values grid, Today groups and report value cards; the sidebar's 2 px goal guide stays (it's a tree line, not a stripe); (2) progress SVGs are decorative next to their visible text (Today count, score number, ladder list), and take a `label` when standing alone; (3) Stretch segment uses Dawn 700 text tone (`--cs-dawn-text`) since Dawn 400 is < 3:1 on white; (4) values grid min card 280 px (1 col at 375, 2 at 768); (5) map nodes and GoalDetail have no stripe change: map already strokes in the value colour, goal detail has no value card (DS-15 page templates).

## Objective

The signature surfaces: hairline cards with the value stripe, value/status/count chips, today progress ring, goal target bar (minimum / target / stretch, stretch in Dawn) and the alignment score dial (Sync, core-and-orbit motif).

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Value stripes, chips and progress colours use the per-theme accents; selected/hover states visible on Night surfaces.
- **Mobile + desktop:** Values grid: 1 column at 375, 2 at 768, auto-fill ≥ 280 px above; progress ring and target bar legible at 375; no hover-only card actions (overflow menu visible on touch).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Card variants: default, interactive, selected; no card in card — _default (hairline), interactive (values grid: hover border-strong + elevation 1 in Daylight / surface-2 in Night), selected via aria-pressed/ring where used; no card in card in the screens reviewed_
- [x] Value stripe + dot used consistently in values grid, goal detail, Today rows, map nodes, report legend — _stripe token on values grid / Today groups / report cards; dot in values grid, sidebar and value chips; map keeps value-colour strokes_
- [x] Progress components as small SVG components (no chart library), themed via tokens, with text equivalents — _ProgressRing (Today), TargetBar (goal ladder), ScoreDial (report, Sync arc + orbit dot + core): SVG, tokens only, unit-tested_
- [x] Replace Bootstrap `ProgressBar`, `Badge`, `ListGroup` where used — _ProgressBar (password meter → segmented .cs-meter, gallery → TargetBar), ListGroup (sessions → .cs-list; CityPicker → combobox popup), Badge (import status, this-device → Chip); progress + list-group partials dropped (CSS headroom 1.9 → 2.8 KB); guard test_

## Outputs

- `components/common/Card`, `Chip`, `ProgressRing`, `TargetBar`, `ScoreDial`

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Signature surfaces on the tokens. One 4 px value-stripe token; interactive cards lift on hover (shadow in Daylight, lighter surface in Night). A `Chip` covers neutral, value (dot), status (icon on the tone's tint) and count. Three small SVG progress pieces, no chart library: Today ring, goal target bar (Stretch in Dawn) and a Sync score dial with the core-and-orbit motif. Each sits next to its text equivalent and every filled part is ≥ 3:1. Bootstrap ProgressBar, ListGroup and Badge are gone and their Sass partials dropped (+0.9 KB CSS headroom). Review sheet: `audit/ds12/_sheet.jpg`.

## Acceptance criteria

- [x] Each progress element has a text alternative and passes non-text contrast (≥ 3:1) — _adjacent visible text; primary / sync / success / dawn-text / border-strong all in check:contrast_
- [x] Values grid, Today and report screenshots reviewed in both themes — _audit/ds12/_sheet.jpg (375/1280 × light/dark)_
