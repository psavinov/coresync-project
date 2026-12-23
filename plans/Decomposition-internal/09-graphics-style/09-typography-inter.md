# I-09.09 · Self-hosted Inter Variable with Cyrillic + type scale

| Field | Value |
|-------|-------|
| **ID** | I-09.09 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.01 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `@fontsource-variable/inter` (Latin + Cyrillic subsets), preload regular, `font-display: swap`
- [x] 2. Type scale 1.25, line heights, tabular numbers for scores
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `npm i @fontsource-variable/inter`; `src/styles/fonts.css` declares 4 `@font-face` blocks (latin, latin-ext, cyrillic, cyrillic-ext; weights 100–900; `font-display: swap`); the browser fetches a subset only when needed (build holds 174 KB of woff2 in total; Latin is ~48 KB). `vite.config.js` plugin `preloadInter` injects a `<link rel="preload" as="font">` for the Latin file into the built `index.html`.
- Tokens: `--cs-font-sans/--cs-font-mono`, scale `--cs-text-sm…3xl` (0.875…2.25 rem), `--cs-leading-body 1.5` / `--cs-leading-heading 1.2`. Bootstrap Sass: Inter, h1–h6 sizes, weights 400/600. `base.css`: body font, heading line height, `.tabular-nums` (also `.badge`, `.progress-bar`). Legacy CSS now uses `var(--cs-font-sans)`.
- The CSS budget check is I-09.24. The `font-size` rules in legacy CSS are still px-based until I-09.07.

## Value

The app finally loads its font (today none is loaded), looks the same on every OS and renders Russian properly.

## Acceptance criteria

- [x] No external font requests (GDPR): fonts come from the build (`typography.test.js` forbids any CDN reference; the template's Poppins/Open Sans were never loaded, only named, so they silently fell back to the system font)
- [x] Russian text renders in Inter: the Cyrillic and Cyrillic-Ext subsets are in the build and `unicode-range` covers U+0400-045F. Not checked by eye in a browser.

