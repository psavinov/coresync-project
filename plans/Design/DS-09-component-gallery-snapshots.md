# DS-09 · Component gallery and visual snapshots

| Field | Value |
|-------|-------|
| **ID** | DS-09 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 1 d |
| **Depends on** | DS-04, DS-05 |
| **Related tasks** | I-09.10 (IconPreview), I-09.23 |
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

- Done, commit 36c2135. Also fixed two slips from my DS-04/DS-05 commits: the light `--bs-link-*-rgb` and the light alert mapping had not been applied; a new test now guards them.

## Objective

A dev-only `/dev/design` route showing every component, state and token in both themes, plus Playwright snapshots of it, so DS-10…DS-14 change one place and see every state.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Gallery has a theme switch and snapshots in both themes.
- **Mobile + desktop:** Snapshots at 375, 768 and 1280 px; gallery itself usable on a phone.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Route only in development builds (tree-shaken in production; test that the production bundle has no gallery code) — _`/dev/design` when `import.meta.env.DEV` or `VITE_DESIGN_GALLERY=1` (the visual build); the post-build guard fails if the `cs-design-gallery` marker reaches a production bundle; production size unchanged_
- [x] Sections: colours (ramps + semantic, with ratios), type scale, spacing, icons (existing preview), buttons, forms, cards, chips, alerts, toasts, dialogs, menus, tabs, progress, empty states, hints — _colours (ramps, surfaces, semantic pairs with live ratios), type, space/radius/elevation, buttons (all variants, disabled, sizes, icon, loading), forms, cards + progress, chips/badges, alerts/toast/spinner/skeleton/empty, dialog/menu/tabs, icons; hints placeholder until DS-20_
- [x] Theme toggle and RTL-safe layout; pseudo-locale — _theme toggle (app / Daylight / Night) + `?theme=`; layout uses logical flex/grid only; pseudo-locale N/A (dev page has no translated text)_
- [x] Visual suite: add a 768 px (tablet) width to `playwright.visual.config.js` for all routes, and a gallery project at 375 / 768 / 1280 × light / dark — _768 px added to every project (`screens` + layout matrix); `gallery.spec.js` per section at 375/768/1280 × light/dark with `threshold: 0.05` + axe contrast; 96 baselines added/updated_

## Outputs

- `src/dev/DesignGallery.js` + snapshots

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Design gallery at `/dev/design` (dev server and the visual build only). It shows every token, with live contrast ratios, and every component state in the active theme, with a theme toggle. The visual suite now covers 768 px for all screens and snapshots the gallery section by section at 375/768/1280 × light/dark. Gallery shots use a tighter pixel threshold, so token retunes show up (closing the DS-04 gap). Its contrast scan found three real app bugs, fixed here: (1) `<Badge bg>` had body-coloured text on the fill (ImportData status badges, 2.8:1), because Bootstrap's badge partial isn't imported; (2) `<code>` (error IDs in toasts) used Bootstrap pink at 4.2:1; (3) in Night, `.text-danger`, `.bg-success` etc. (30 files) still used the light colours (3.4:1), because the `--bs-*-rgb` triplets weren't themed. Sheets: `audit/ds09/gallery-*.png`. Unit tests 1368/1368, visual 42/42, layout green; production build unchanged.

## Acceptance criteria

- [x] Gallery renders every component listed in `Design-System.md` §6
- [x] Production build unchanged in size — _CSS/JS identical before and after; gallery chunk absent_
