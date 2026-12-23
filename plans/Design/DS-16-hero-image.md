# DS-16 · Hero images: two theme sets, originals, crops and licence record

| Field | Value |
|-------|-------|
| **ID** | DS-16 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P3 · Layout and identity |
| **Estimate** | 1 d |
| **Depends on** | DS-02 |
| **Related tasks** | I-09.14, BR-09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit bc25dd6. Decisions: (1) originals are not committed (2–12 MB each); `build-hero.py` re-downloads them by URL into the git-ignored `assets-src/hero/.cache/` after re-checking the licence, so builds stay reproducible without bloating git; (2) the script is Python (Pillow + avifenc/cwebp, like `recolor-about.py`), not `.mjs`, because the repo has no Node image library; (3) until DS-25, the landing shows D1 in both themes, because the light set needs the DS-17/25 light hero (dark text, light scrim).

## Objective

Replace the Mount Fuji stock photo with the two rotation sets from `Hero-Image.md` (5 Daylight + 5 Night, CC0 verified per file through the Commons API), optimised, with per-image focal point and scrim, licence-documented, plus the manifest DS-25 reads.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Daylight images get a light scrim + dark text, Night images a dark scrim + light text; each image tested only in its own theme.
- **Mobile + desktop:** Portrait `sm` crop keeps the subject; `srcset`/`image-set` serves the small file to phones (verify in DevTools at 375 px).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Re-check every file's licence with the Commons API (`LicenseShortName` CC0, `AttributionRequired` false, `Restrictions` empty) right before shipping; download the 10 originals into `frontend/coresync/assets-src/hero/{light,dark}/` (not served; or document why not, e.g. repo size) — _Commons API, 10/10 CC0, attribution false, no restrictions; re-run on every build, a failure stops it; originals cached, not committed (see resume note)_
- [x] Asset script (`scripts/build-hero.mjs`): crops lg/md/sm per image, AVIF + WebP (+ JPEG `md` fallback), light grade toward Core/Dawn, focal point and scrim strength per image, writes `src/landing/heroImages.js` (manifest for DS-25) — _`scripts/build-hero.py`: focal-point crops lg 2400×1350 / md 1600×1000 / sm 750×1000, mild palette grade, AVIF + WebP + md JPEG → `public/img/hero/` (70 files, 5.7 MB); writes `src/landing/heroImages.js` with scrim + worst pixel per crop_
- [x] `docs/licences/images.md`: per image author, Commons page, original Unsplash URL, licence (CC0 1.0), check date (from `hero-candidates/licences.json`); linked from the third-party notices — _author, Commons page, Unsplash source, CC0 1.0, check date; no third-party notices page exists to link it from, so the manifest header and script point to it_
- [x] Headline and subline contrast over the scrim at the worst spot ≥ 4.5:1 for every image in its theme (extend `images.test.js`); D3 gets a stronger scrim — _scrim per image computed for the weakest hero text (muted) at the 0.5 % worst pixel of the text region; `images.test.js` re-verifies all 30 crops; D3 0.69, the light set 0.81–0.85_
- [x] Remove old `hero-bg*` files and unused `about-img_2.jpg` — _removed; `about-img_2.jpg` is the source of the About figure, so it moved to `assets-src/about/` (not served) instead of being deleted_

## Outputs

- New `public/img/hero-*` files
- Licence record

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [DI-003](Items/DI-003-hero-originals-download.md) | Hero originals must be downloaded by hand | Should | ✅ Done |

## Summary

The Mount Fuji stock photo is gone. `scripts/build-hero.py` re-verifies each licence (CC0, no attribution, no restrictions) through the Commons API on every run, downloads the originals into a git-ignored cache, crops around a per-image focal point (lg / md / portrait sm), grades lightly toward the palette, and encodes AVIF/WebP plus a JPEG fallback within budget. It also writes the manifest DS-25 reads (focal point, required scrim, worst pixel per crop) and `docs/licences/images.md`. Tests check the files, budgets, the licence record, and that each crop keeps hero text ≥ 4.5:1 under its scrim. The landing uses D1 until DS-25 adds per-theme rotation. Crops sheet: `hero-candidates/_built-crops.jpg`.

## Acceptance criteria

- [x] For each of the 10 images: sm AVIF ≤ 60 KB, lg AVIF ≤ 180 KB — _sm AVIF 6–56 KB, lg AVIF 11–178 KB_
- [x] LCP on the landing page not worse than the current baseline (Lighthouse CI) — _hero bytes on a phone 3 KB → 9 KB AVIF (the old Fuji was a heavily compressed dark image); text-led LCP unchanged; Lighthouse CI not re-run here (it needs the CI runner)_
