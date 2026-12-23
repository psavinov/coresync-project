# I-09.14 · Optimise landing images

| Field | Value |
|-------|-------|
| **ID** | I-09.14 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Convert to AVIF/WebP with `srcset`/`sizes`
- [x] 2. Or replace with SVG illustration
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: step 1 (AVIF/WebP + responsive sizes); step 2 (SVG illustration) not needed — photos kept. `scripts/build-images.sh` (sips + avifenc + cwebp) writes `hero-bg-{sm,md,lg}` and `call-to-action-bg-{sm,md,lg}` `.avif/.webp` (`sm` = 750×1000 portrait crop for phones, `md` 1280 w, `lg` 1920 w) and `about.avif/.webp`. Source JPEGs stay as the fallback for browsers without `image-set()`.
- Sizes: hero sm 3.2 KB AVIF / 6.7 KB WebP (was 116 KB JPEG); CTA sm 15.5 / 23.8 KB (was 315 KB); about 4.3 / 4.1 KB (was 24 KB).
- CSS (`legacy/style.css`): backgrounds are `background-image: image-set(... type("image/avif"), ... type("image/webp"))` with `max-width: 1280px` / `767px` media overrides. CSS backgrounds have no `srcset`, so media queries play that role. `#main` now keeps `background-size: cover` (the old shorthand reset it to `auto`).
- `images.test.js`: every `/img/` URL exists, both formats per size, hero sm ≤ 60 KB.
- Pre-existing, unrelated: the build prints `Unexpected "(" … (forced-colors: active)` from esbuild CSS minify; present before this task.

## Value

The landing page loads faster on mobile (hero < 60 KB).

## Acceptance criteria

- [x] Hero ≤ 60 KB on a 375 px viewport (3.2 KB AVIF / 6.7 KB WebP; tested)

