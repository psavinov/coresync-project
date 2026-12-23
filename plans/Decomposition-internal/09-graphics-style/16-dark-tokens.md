# I-09.16 · Dark theme tokens mapped onto Bootstrap colour modes

| Field | Value |
|-------|-------|
| **ID** | I-09.16 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-09.01, I-09.05 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `[data-bs-theme=dark]` tokens from §9.7.2
- [x] 2. Override `--bs-*` variables from tokens so react-bootstrap components theme automatically
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `tokens.css` has a `[data-bs-theme="dark"]` block ("CoreSync Night", §9.7.2) redefining every colour token (all except fixed `--cs-white`) plus `color-scheme: dark`. New tokens in both themes: `--cs-surface-2` (raised/hover) and `--cs-on-accent` (text on the amber accent; the old `text on accent` pair failed in dark).
- Dark choices beyond the table: `--cs-navy` → `#93C5FD` (it's used as accent text/border, and dark text sits on it); inverse tokens stay a dark band with white text (they're used over photos); overlays/shadows darker.
- `--bs-*` colour-mode variables (body bg/colour, secondary/tertiary bg, border, primary, link, status, focus ring) come from tokens in the dark block. `vendor.css` maps `.btn-primary`/`.btn-outline-primary`/`.btn-success|danger|info`/`.bg-primary` to tokens in dark (Bootstrap compiles those from Sass).
- Surfaces that used fixed white (`body`, About section/content, mobile nav sheet) now use `--cs-surface`, so they follow the theme.
- `contrast.js`: `parseTokens` = light only, new `parseThemes()` → `{light, dark}`; `npm run check:contrast` checks 74 pairs (37 per theme), all pass. Tests: `darkTokens.test.js`.
- Nothing switches the attribute yet: I-09.18 (no-FOUC script) and I-09.20 (ThemeProvider). Not checked by eye. CSS bundle is 34.8 KB gzip, right at the 35 KB budget (I-09.24).

## Value

A complete "CoreSync Night" theme where every token has a contrast-checked dark value.

## Acceptance criteria

- [x] All dark text tokens meet AA on bg and surface (`check:contrast` + `darkTokens.test.js`)

