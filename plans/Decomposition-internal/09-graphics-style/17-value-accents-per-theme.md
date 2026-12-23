# I-09.17 · Per-theme value accents (`accentFor`)

| Field | Value |
|-------|-------|
| **ID** | I-09.17 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-09.16, I-09.03 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `src/theme/valuePalette.js` static tint table
- [x] 2. `accentFor(color, theme)` OKLCH lightness adjustment for custom colours
- [x] 3. Inline styles become `--value-color` variables
- [x] 4. Property test with random colours
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `src/theme/valuePalette.js` — `PALETTE_ACCENTS` (§9.7.3 table, light/dark per palette colour), OKLab/OKLCH conversion, `accentFor(color, theme)` (table hit → table; already ≥ 3:1 → unchanged; else step OKLCH L by 0.02 away from the surface, easing chroma, until ≥ 3:1 vs `#FFFFFF` / `#1E293B`), `valueColorVars(color, theme)` → `{--value-color (accent), --value-fill (stored)}`.
- Inline colours replaced: ValueCard (`background` → `var(--value-fill)`), GoalCard (node border → `var(--value-color)`, body/footer fills → `var(--value-fill)`), report heart/flag icons (`.value-accent` → `var(--value-color)`). Text-on-fill still uses `getContrastColor`. Components read `useTheme().resolved`. Stored colours never change.
- Tests: `src/__tests__/theme/valuePalette.test.js` — table ≥ 3:1 in both themes, OKLCH round-trip, property test with 500 seeded random colours (contrast + hue drift < 0.6 rad), edge cases.
- PDF export currently captures whatever theme is on screen; forcing light for print/PDF is still open (§9.7.4, fits I-09.22/I-09.23).

## Value

Value colours stay visible (≥ 3:1) in both themes without changing stored data.

## Acceptance criteria

- [x] Random colours reach ≥ 3:1 in both themes (500-colour property test)

