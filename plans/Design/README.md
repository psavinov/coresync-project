# Design system, visual identity and UX: plan

**Status:** planned (not implemented) · **Tracker:** [`Design.md`](Design.md) (generated) · **Specs:** [`Design-System.md`](Design-System.md) · [`UX-Hints.md`](UX-Hints.md) · [`Hero-Image.md`](Hero-Image.md)

## Why

Plan 09 fixed the *foundations*: tokens, contrast, Inter, Lucide and custom icons, dark mode, npm Bootstrap with Sass, CSS Modules, budgets. But the app still **looks like a Bootstrap theme**: stock buttons, alerts, cards and form controls, a generic Material-like blue, the template's uppercase header and landing layout, and a stock Mount Fuji hero that says "travel", not "your values". Nothing in the look tells the product's story, and help is either on demand (good) or missing (no contextual tips for the few genuinely new concepts).

## Goals

1. **Own visual identity** that expresses the product: *Calm core, warm dawn*: deep Core blue for structure, a single warm Dawn highlight per screen for today and the stretch, Sync teal for alignment; signature value stripe and core-and-orbit motif (`Design-System.md` §1).
2. **One unified palette** with primitive ramps and semantic tokens, **light (Daylight) and dark (Night)** themes, every text pair ≥ WCAG AA (§2).
3. **Layout and positioning principles** applied consistently: page header pattern, one primary action per screen, four page templates, grid and spacing rhythm (§5).
4. **Own component look** over react-bootstrap behaviour, visible in a dev gallery and guarded by snapshots (§6).
5. **Hero images that fit the meaning and the theme**: 5 Daylight + 5 Night, CC0 verified per file, rotating at random per session (`Hero-Image.md`, DS-16, DS-25).
6. **Clear and easy to use:** fix-first (copy, defaults, disclosure), then a minimal set of **contextual tips (≤ 8) that can be dismissed for good, turned off entirely and reset** (`UX-Hints.md`).

## Non-goals

New logo (DI-001, deferred) · switching away from Bootstrap/react-bootstrap (plans/09 §9.2 still holds) · multi-step product tours or welcome carousels · a compact density mode · new features.

## Phases (25 tasks, ≈ 20.5 days)

| Phase | Tasks | Outcome |
|-------|-------|---------|
| **P0 · Foundation** | DS-01 visual audit · DS-02 brand decisions (owner) · DS-03 CSS budget headroom | Baseline screenshots, signed-off concept, room in the CSS budget |
| **P1 · Tokens** | DS-04 ramps + semantic tokens · DS-05 Night v2 · DS-06 value/chart palettes · DS-07 typography · DS-08 space/shape/elevation/motion | New palette and type everywhere through tokens |
| **P2 · Components** | DS-09 gallery + snapshots · DS-10 buttons/links · DS-11 forms · DS-12 cards/chips/progress · DS-13 feedback · DS-14 overlays/navigation | No stock Bootstrap look left |
| **P3 · Layout and identity** | DS-15 page templates · DS-16 hero image sets · DS-25 random hero per theme · DS-17 landing · DS-18 illustrations/motif | Consistent screens; new first impression |
| **P4 · UX and hints** | DS-19 friction audit · DS-20 hint system · DS-21 tip content · DS-22 microcopy · DS-23 progressive disclosure | Self-explaining UI; few, dismissible tips |
| **P5 · Close** | DS-24 docs, guards, acceptance | `docs/design-system.md`, lint guards, before/after sign-off |

**Order:** DS-01 → DS-02 and DS-03 (parallel) → DS-04 → DS-05…DS-08 → DS-09 → DS-10…DS-14 (any order) → DS-15 → DS-17. DS-16 (hero sets) can run right after DS-02; DS-25 (random selector) after DS-05 and DS-16, before DS-17. P4 can start after DS-01 (DS-19 needs only the audit) and run in parallel with P1–P3; DS-20 needs the gallery (DS-09). DS-24 last.

## Principles

- **Tokens first.** Components only use semantic tokens; primitives live only in `tokens.css` (stylelint). Changing a colour is one line.
- **Contrast is tested, not hoped for.** Every text pair in both themes is in `contrast.js`; visual snapshots in both themes for the gallery and key routes.
- **Restyle, don't rebuild.** react-bootstrap keeps behaviour and accessibility; we replace the look via Sass variables and CSS Modules.
- **Budgets stay.** CSS ≤ 35 KB gzip (DS-03 makes room first; DI-002), fonts ≤ 120 KB per page, hero AVIF ≤ 60/180 KB.
- **Fix the UI before adding a hint.** A tip exists only for a new concept or an invisible interaction; dismissed means gone on every device.
- **Plan first, code later.** This folder is the plan; implementation starts on the owner's go, task by task.

## Item priorities

| Priority | Meaning |
|----------|---------|
| **Blocker** | Breaks the build, accessibility (AA) or a licence requirement |
| **Must** | Before the redesign ships |
| **Should** | Before wider beta waves |
| **Could** | Nice to have; may be ⚪ Deferred |

## Workflow

1. Pick the next task (respect **Depends on**); set **Status** 🟨; fill **Resume notes** when pausing.
2. Walk the checklist. Gaps or deferrals → copy `_TEMPLATE-item.md` to `Items/DI-NNN-<slug>.md` and list it in the task's Items table.
3. Commit in small steps `[DS-NN] <summary>` (CLAUDE.md format; no body, no trailers). Token changes and the contrast test change in the same commit; intentional snapshot updates in the same commit as the style change.
4. Tick progress steps and run `python3 plans/Design/sync-design.py` to rebuild [`Design.md`](Design.md).
5. Plan-only material (screenshots, mock-ups, hero previews) stays in this git-ignored folder; anything the app or docs need goes to the repo (`frontend/coresync/…`, `docs/design-system.md`, `docs/licences/images.md`).
6. A task is ✅ only after step 4: verified on the full matrix (light + dark × 375 / 768 / 1280 px, `Design-System.md` §10) with budgets green.

## Relation to other plans

- **Plan 09 (I-09.*)**: this plan extends it; tokens, icons, theme switching, budgets and the visual suite are reused, not redone.
- **Plan 04 (I-04.*)**: editors, toasts, Today, onboarding and map get the new look and layout rules; behaviour unchanged.
- **Plan 14 (I-14.*)**: tips use the consented analytics events, link to help pages (I-14.14) and share the budget with "What's new" (I-14.15).
- **Simplification CS-14 (styles/theme):** coordinate; DS-03 and DS-24 remove dead CSS that CS-14 would otherwise find.
- **Beta-Readiness:** BR-09 (third-party notices: hero licence record), BR-07 (a11y audit re-run after DS-24), BR-20 (activation funnel informs DS-19).

## Layout

```
Design/
  README.md                this plan
  Design.md                generated tracker (don't edit)
  Design-System.md         concept, palette (light + dark), type, space, layout principles, components, voice
  UX-Hints.md              clarity principles, hint tiers and rules, storage/API, tip catalogue
  Hero-Image.md            criteria, licence verification, Daylight and Night sets, rotation
  hero-candidates/         light/ and dark/ previews, _review-light.jpg, _review-dark.jpg, licences.json
                           (_superseded-unverified/: first shortlist, don't use)
  sync-design.py           rebuilds the tracker
  _TEMPLATE-task.md  _TEMPLATE-item.md
  DS-NN-<slug>.md          25 tasks
  Items/DI-NNN-<slug>.md   gaps, deferrals, decisions
```
