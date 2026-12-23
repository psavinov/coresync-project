# I-09.15 · Empty-state illustrations

| Field | Value |
|-------|-------|
| **ID** | I-09.15 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.11 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Line-art SVGs < 5 KB each using token colours
- [ ] 2. Final art by a designer when available
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (dev part; designer art still open): `src/illustrations/Illustration.js` — `<Illustration name label?>` with five 160×120 line drawings (`values`, `goals`, `today`, `report`, `community`), each < 5 KB, decorative unless `label`. Colours only from tokens via `Illustration.module.css` (`--cs-primary-subtle` backdrop, `--cs-text-muted` lines, `--cs-primary` accents, `--cs-accent` star), so dark mode works with no extra code; checked in a light/dark render sheet.
- Used on the empty Values, Goals and Actions screens (above the existing alert + quote). `report` and `community` wait for those screens (report v2 / plan 06).
- Tests: `src/__tests__/components/illustrations.test.js`.

## Value

Empty screens (Today, no values, no goals, empty report, community) feel friendly and on-brand.

## Acceptance criteria

- [x] Illustrations theme automatically in dark mode (token-only colours; tested)

