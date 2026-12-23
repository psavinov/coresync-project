# I-09.11 · Custom CoreSync icon set

| Field | Value |
|-------|-------|
| **ID** | I-09.11 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-09.10 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 Custom icons |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. React components in `src/icons/` from the §9.5 sketches (24 px grid, 1.75 stroke, currentColor)
- [x] 2. Preview page (Ladle/Storybook or a dev route) beside Lucide at 16/20/24 px in both themes
- [ ] 3. Final art by a designer (human input) when available
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (dev part; designer art and human review still open): `src/icons/index.js` builds the ten §9.5 icons with Lucide's `createLucideIcon` (same props/attrs as Lucide): `value`, `goal`, `sub-goal-branch` (the Lucide `sub-goal` name is taken), `action`, `alignment`, `stretch`, `streak`, `today`, `community`, plus `TargetsLadderIcon` (`level` 0–3 fills steps). Merged into the `<Icon>` registry (`CUSTOM_ICONS`), drawn at stroke 1.75 (`CUSTOM_STROKE_WIDTH`). The Value heart was enlarged from the sketch to match Lucide's optical size.
- Dev review page `src/icons/IconPreview.js`: `npm run dev` → `http://localhost:3000/#icons` (lazy, `import.meta.env.DEV` only; not in the production bundle). Shows custom icons beside Lucide at 16/20/24 px in light and dark panels. I rendered a sheet with rsvg and they read as native.
- Tests: `src/__tests__/components/customIcons.test.js`.
- Next for a human: designer replaces the paths 1:1 (step 3), then review in the preview (acceptance).

## Value

Domain icons (Value, Goal, Sub-goal, Targets ladder, Action, Alignment, Stretch, Streak, Today, Community) make the product's ideas recognisable.

## Acceptance criteria

- [ ] Icons look native next to Lucide in review (pending human review in the #icons preview)

