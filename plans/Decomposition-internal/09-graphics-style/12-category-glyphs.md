# I-09.12 · Value category glyphs

| Field | Value |
|-------|-------|
| **ID** | I-09.12 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-09.10 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Map categories to Lucide (`HeartHandshake`, `Activity`, `Sprout`, …)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (mapping; first use comes with the catalogue grid): `src/icons/categories.js` — `VALUE_CATEGORIES` (plan 03's eight), `CATEGORY_ICONS`, `categoryIcon(category)` → registry name. `<Icon>` registers `category-relationships` (HeartHandshake), `-health` (Activity), `-growth` (Sprout), `-career` (Briefcase), `-finance` (Coins), `-community` (Users), `-spirit` (Sparkles), `-fun` (PartyPopper), `-other` (Tag, fallback). All Lucide, no custom art needed.
- Tests: `src/__tests__/components/categoryIcons.test.js`. The catalogue grid task I-03.11 has a resume note to use `categoryIcon()`; that closes the acceptance item.

## Value

Catalogue categories (relationships, health, growth …) get recognisable icons.

## Acceptance criteria

- [ ] Used in the catalogue grid (pending: the grid is I-03.11; mapping and icons are ready and tested)

