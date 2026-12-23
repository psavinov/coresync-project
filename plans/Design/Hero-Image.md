# Main background (hero) images: two theme sets, licences, rotation

Owner review for DS-16 (assets) and DS-25 (random selector). Files in [`hero-candidates/`](hero-candidates/):
`light/` and `dark/` (1 920 px previews), [`_review-light.jpg`](hero-candidates/_review-light.jpg) and [`_review-dark.jpg`](hero-candidates/_review-dark.jpg) (each image behind the real hero layout in its theme, with measured contrast), [`licences.json`](hero-candidates/licences.json) (machine-readable licence record).

## Decision (D4 in `Design-System.md` §0, confirmed by the owner and implemented in DS-16 and DS-25)

- The hero **rotates randomly** among 5 images, from the set that matches the active theme: **Daylight** gets bright, airy images with a light scrim and dark text; **Night** gets dark images with a dark scrim and light text (DS-25).
- **Every image is CC0 1.0, verified per file** (see below). The first shortlist (StockSnap / rawpixel previews) is **superseded**: both sites refuse automated access, so its licences could only be read from search-index metadata, not confirmed at the source. It's kept in `hero-candidates/_superseded-unverified/` for reference only. **Don't use it.**

## Licence verification

| Check | Result for all 14 files (10 + 4 reserves) |
|-------|------------------------------------------|
| Source | Wikimedia Commons; each file is a photo originally published on Unsplash under CC0 (Unsplash's licence before June 2017) and imported to Commons with that licence |
| Licence (Commons API `extmetadata.LicenseShortName`) | **CC0** · "Creative Commons Zero, Public Domain Dedication" |
| Commercial use | ✔ allowed (CC0 waives all copyright, worldwide) |
| Attribution required (`AttributionRequired`) | **false** (we still credit authors in `docs/licences/images.md`) |
| Restrictions (`Restrictions`: personality rights, trademarks, …) | **none** on any file |
| People / brands / landmarks | No recognisable people or brands; L/D images are landscapes, D3 shows the Annapurna range (natural landmark, no restriction) |
| Originals | Downloadable from the Commons page (3 500–7 360 px), so DS-16 needs no manual download |

What CC0 doesn't cover: it says nothing about third-party rights *in* the picture (people, trademarks, private property). That's why the criteria exclude recognisable people and brands, and why the `Restrictions` field was checked for each file. DS-16 re-runs the same API check right before shipping (the record may change) and stores the result in `docs/licences/images.md`.

## Criteria

| Criterion | Daylight set | Night set |
|-----------|-------------|-----------|
| Overall tone | Bright, airy, mist, soft dawn light | Dusk, blue hour, stars, a warm glow on the horizon |
| Text treatment | Light scrim (Ink 50 at ~78 %) + `--cs-text` headline | Dark scrim (Ink 950 at ~72 %) + `--cs-text` (Night) headline |
| Calm left 55 % | Sky, mist or water behind the headline | Sky or dark land behind the headline |
| Palette fit | Cool blue / grey base, one warm accent (Dawn) | Core navy base, one warm accent (Dawn) |
| Meaning | Path, horizon, summit, rising above | The star of the logo, aspiration, quiet reflection |
| Mobile | Subject survives a 3:4 portrait crop (focal point recorded in DS-16) | Same |

Contrast below is measured on the mock-up under the headline and subline, worst pixel and 1st percentile (to discount single stars). Every main image passes AA for the headline (≥ 4.5:1) and the 16 px subline (≥ 4.5:1); D3's worst pixel is 4.0 because of individual bright stars, so it gets a slightly stronger scrim in DS-16.

## Daylight set (5 + 2 reserves)

| # | File | Idea | Headline / subline contrast (min) | Original | Author · source |
|---|------|------|-----------------------------------|----------|-----------------|
| **L1** | `light/L1-sunrise-above-clouds.jpg` | Sun rising over a sea of clouds: a new day, rising above | 15.2 / 7.0 | 4570×3047 | Alice Donovan Rouse · [Commons](https://commons.wikimedia.org/wiki/File:Mountain_sunrise_(Unsplash).jpg) |
| **L2** | `light/L2-misty-shore-calm.jpg` | Misty shore, still water: calm reflection | 12.1 / 5.5 | 4795×3176 | Gustavo Barral · [Commons](https://commons.wikimedia.org/wiki/File:Misty_Mountain_Shore_(Unsplash).jpg) |
| **L3** | `light/L3-road-through-misty-valley.jpg` | A road winding through a misty valley: the path to a goal | 9.9 / 4.6 | 3500×2291 | Fritz Bielmeier · [Commons](https://commons.wikimedia.org/wiki/File:Misty_Mountain_Roads_(Unsplash).jpg) |
| **L4** | `light/L4-pastel-peak-in-cloud.jpg` | A snowy peak in pastel cloud: aspiration, soft | 12.9 / 5.9 | 5275×3517 | Mickael Tournier · [Commons](https://commons.wikimedia.org/wiki/File:Mountains_in_the_cloud_(Unsplash).jpg) |
| **L5** | `light/L5-misty-mountain-plain.jpg` | A mountain rising from a quiet plain: steady, grounded | 13.5 / 6.1 | 7221×3369 | Jeremy Goldberg · [Commons](https://commons.wikimedia.org/wiki/File:Misty_Icelandic_mountain_(Unsplash).jpg) |
| LR1 | `light/LR1-ridge-pale-dawn.jpg` | Ridge against a pale dawn | 13.6 / 6.5 | 5472×3249 | Jason Blackeye · [Commons](https://commons.wikimedia.org/wiki/File:Greek_mountains_at_dusk_(Unsplash).jpg) |
| LR2 | `light/LR2-foggy-snow-valley.jpg` | Snowy valley in fog (very light, minimal) | 11.0 / 5.0 | 4896×3264 | Gabriel Santiago · [Commons](https://commons.wikimedia.org/wiki/File:Foggy_mountains_(Unsplash).jpg) |

## Night set (5 + 2 reserves)

| # | File | Idea | Headline / subline contrast (min) | Original | Author · source |
|---|------|------|-----------------------------------|----------|-----------------|
| **D1** | `dark/D1-layered-ridges-dusk.jpg` | Layered blue ridges under a warm sky: many goals, one landscape | 9.1 / 5.2 | 5012×2230 | Joey Kyber · [Commons](https://commons.wikimedia.org/wiki/File:Mountainous_landscape_at_dusk_(Unsplash).jpg) |
| **D2** | `dark/D2-peak-silhouette-sunset.jpg` | Peak silhouette with the last sun: the end of a good day | 10.1 / 4.9 | 6016×4000 | arvin febry · [Commons](https://commons.wikimedia.org/wiki/File:Mountain_silhouette_at_dusk_(Unsplash).jpg) |
| **D3** | `dark/D3-stars-over-glowing-peak.jpg` | Stars over a glowing peak: the logo's star, stretch goals | 8.0 / 4.0 (p1 5.3), stronger scrim | 4240×2832 | Arto Marttinen · [Commons](https://commons.wikimedia.org/wiki/File:Shooting_stars_over_Annapurna_mountains_(Unsplash).jpg) |
| **D4** | `dark/D4-lone-peak-blue-hour.jpg` | One clear peak at blue hour: a goal worth reaching | 12.5 / 5.9 | 5894×3266 | Nathan Anderson · [Commons](https://commons.wikimedia.org/wiki/File:Silverthorne_peak_at_dusk_(Unsplash).jpg) |
| **D5** | `dark/D5-milky-way-lake.jpg` | Milky Way over a mountain lake: quiet reflection at night | 10.3 / 5.1 | 7360×4912 | Andrew Coelho · [Commons](https://commons.wikimedia.org/wiki/File:Milky_Way_Lake_Mountains_(Unsplash).jpg) |
| DR1 | `dark/DR1-milky-way-coast-dawn.jpg` | Milky Way over the coast before dawn | 6.7 / **3.4**: needs a stronger scrim | 5527×3685 | Robson Hatsukami Morgan · [Commons](https://commons.wikimedia.org/wiki/File:Milky_Way_Big_Sur_(Unsplash).jpg) |
| DR2 | `dark/DR2-volcano-sunrise-haze.jpg` | Volcano in warm pre-dawn haze | 12.0 / 5.1 | 5400×3600 | Azhar J · [Commons](https://commons.wikimedia.org/wiki/File:Mount_Agung_Sunrise_(Unsplash).jpg) |

**Recommendation:** ship L1–L5 and D1–D5 as the two rotation sets. Pairs that work well when the theme switches mid-visit (same mood, different light): L1↔D1, L2↔D5, L3↔D2, L4↔D3, L5↔D4. Reserves replace any image the owner rejects.

## Libraries considered

| Library | Licence | Commercial | Attribution | Used? |
|---------|---------|-----------|-------------|-------|
| **Wikimedia Commons** (CC0 files only) | CC0 1.0 | ✔ | not required | **Yes**: licence readable per file through the public API; originals downloadable |
| Unsplash | Unsplash License (CC0 before June 2017) | ✔ | not required | Indirectly: the chosen files are Unsplash photos re-published on Commons under CC0 |
| StockSnap, rawpixel (CC0 collection) | CC0 1.0 | ✔ | not required | No: licence pages and image pages refuse automated access (HTTP 403), so per-file verification wasn't possible; superseded |
| Pexels, Pixabay | own licences | ✔ | not required | No: block automated access; possible for manual additions later (record the licence page in the same way) |

## What DS-16 does with the sets

1. Re-check each file's licence with the Commons API, download the originals into `frontend/coresync/assets-src/hero/{light,dark}/` (not served), write `docs/licences/images.md` (author, Commons page, original source, licence, check date).
2. Per image: crops `lg` 2400×1350, `md` 1600×1000, `sm` 750×1000 (portrait, focal point recorded), AVIF + WebP (JPEG only for `md` as the last fallback); budgets ≤ 180 KB `lg` AVIF, ≤ 60 KB `sm` AVIF; light colour grade toward Core/Dawn.
3. Scrim strength per image (D3 and any reserve stronger) so the headline and subline reach ≥ 4.5:1 at the worst spot (extended `images.test.js` checks every image in its theme).
4. Generates the manifest that DS-25 reads; removes the old `hero-bg*` files.
