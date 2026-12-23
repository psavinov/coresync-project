# I-09.10 · `<Icon>` component and Lucide migration; drop icon font

| Field | Value |
|-------|-------|
| **ID** | I-09.10 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-09.01 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 Base set |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `<Icon name label? size>`: decorative by default, `role=img` + title with label
- [x] 2. Map the 36 `bi-*` usages to Lucide
- [x] 3. Remove Bootstrap Icons font and CSS
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `lucide-react` (1.x) + `src/components/common/Icon.js`. `<Icon name label? size filled className …rest>`: decorative (`aria-hidden`, `focusable=false`) by default; `label` → `role=img` + `aria-label` + `<title>`; if the caller passes `role`/`aria-label` (e.g. `clickable()`), it is not hidden. Classes `cs-icon cs-icon-<name>`; tests select icons by `.cs-icon-<name>`.
- Registry `ICONS` maps app names → Lucide (explicit imports, tree-shaken). Brand marks (twitter/facebook/instagram/linkedin) were removed from Lucide 1.x, so they're rebuilt with `createLucideIcon` from the old ISC shapes. Add new icons to the registry; I-09.11/12 extend it with custom glyphs.
- All `bi-*` usages (≈60 incl. ProfileBar/Settings/Contact) converted; old `-fill` heart/flag use `filled`. `base.css`: `.cs-icon` baseline alignment + `pointer-events: none` on SVG children; GoalCard/ValueCard click guards now use `closest()` so clicks on an inner `<path>` still count.
- Removed `public/css/bootstrap-icons.min.css` + `public/css/fonts/` (woff/woff2) and the `<link>` in `index.html`; legacy `… i {` selectors now target `.cs-icon`; dead `.bi-diagram` rule removed. `Icon.test.js` forbids the font and any `bi bi-` class.
- Not checked by eye in a browser (icon sizes/alignment in the header, canvas cards, contact section).

## Value

Accessible, tree-shaken SVG icons replace an 86 KB icon font that's invisible in high-contrast mode.

## Acceptance criteria

- [x] No icon font shipped
- [x] Meaningful icons have accessible names

