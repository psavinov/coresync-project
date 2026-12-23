# I-09.01 · Design tokens (light) with on-brand accessible colours

| Field | Value |
|-------|-------|
| **ID** | I-09.01 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.3, §9.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `src/styles/tokens.css` with §9.3 tokens (primary, navy, accent, status, text, borders, spacing, radius, shadows)
- [x] 2. Replace `#2dc997` and other hard-coded colours with tokens
- [x] 3. Contrast check script for token pairs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `frontend/coresync/src/styles/tokens.css` (§9.3 brand/status/text/surface/border tokens + primary-subtle, on-primary, inverse surface/text, overlays, focus ring, spacing, radius, shadows; also maps `--bs-body-color`, `--bs-link-*`), imported first in `src/index.js`.
- `public/css/style.css` and `index.css`: every hex/rgba/named colour replaced by a token (template green → `--cs-primary`, its hovers → `--cs-primary-hover`, #666/#111/#333 → `--cs-text`, greys → `--cs-text-muted`/`--cs-border`/`--cs-bg`, dark bands → `--cs-surface-inverse`, shadows → `--cs-shadow-*`). Originals were backed up only in the session scratchpad.
- Contrast: `src/styles/contrast.js` (parseTokens, WCAG ratio, PAIRS) + `scripts/check-contrast.mjs` (`npm run check:contrast`, exits 1 on failure) + unit test.
- Not in scope: Bootstrap's own `.btn-primary` etc. still use Bootstrap blue `#0d6efd` from the static CSS until Sass theming (I-09.05); `getContrastColor()` is I-09.02. Not visually reviewed in a browser yet.

## Value

The brand blue replaces the template's mint green (which fails contrast at 2.1:1), and every colour comes from one token file.

## Acceptance criteria

- [x] All text tokens ≥ 4.5:1 on their backgrounds (35 pairs, `npm run check:contrast`)
- [x] No template green remains (`src/__tests__/util/designTokens.test.js` also forbids any raw hex/rgba in the app CSS)

