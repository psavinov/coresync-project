#!/usr/bin/env python3
"""
Hero image sets (DS-16): 5 Daylight + 5 Night photos, CC0 from Wikimedia Commons.

  python3 scripts/build-hero.py            licence check → download originals (cached) → crops → encode → manifest
  python3 scripts/build-hero.py --check    licence check only

1. Licence: every file is re-checked with the Commons API before anything is built (LicenseShortName CC0,
   AttributionRequired false, no Restrictions); any other answer stops the build.
2. Originals are downloaded into assets-src/hero/.cache/ (git-ignored: 2–12 MB each, re-downloadable by URL).
3. Per image and size: crop around the focal point (lg 2400×1350, md 1600×1000, sm 750×1000 portrait), a light grade
   toward the palette (Daylight: warm highlights; Night: Core-blue shadows), then AVIF (avifenc) + WebP (cwebp), and a
   JPEG md as the last fallback, into public/img/hero/.
4. Scrim: the alpha of the theme's page colour that the text region needs so the subline (the weakest text) reaches
   4.5:1 against the brightest (Night) / darkest (Daylight) 0.5 % of pixels there. Stored in the manifest with that
   worst pixel, so src/__tests__/util/images.test.js can re-verify without decoding images.
5. Writes src/landing/heroImages.js (read by the random hero selector, DS-25) and docs/licences/images.md.

Needs Python 3 with Pillow, and avifenc + cwebp on the PATH (Homebrew: libavif, webp).
"""
import json
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'assets-src' / 'hero' / '.cache'
OUT = ROOT / 'public' / 'img' / 'hero'
MANIFEST = ROOT / 'src' / 'landing' / 'heroImages.js'
DOC = ROOT / 'docs' / 'licences' / 'images.md'
UA = 'CoreSyncHeroBuild/1.0 (licence check; contact via project repository)'

# id, theme, Commons title (plans: Hero-Image.md, hero-candidates/licences.json), focal point (x, y as fractions)
IMAGES = [
    ('L1', 'light', 'File:Mountain sunrise (Unsplash).jpg', (0.32, 0.6)),
    ('L2', 'light', 'File:Misty Mountain Shore (Unsplash).jpg', (0.78, 0.62)),
    ('L3', 'light', 'File:Misty Mountain Roads (Unsplash).jpg', (0.45, 0.66)),
    ('L4', 'light', 'File:Mountains in the cloud (Unsplash).jpg', (0.56, 0.66)),
    ('L5', 'light', 'File:Misty Icelandic mountain (Unsplash).jpg', (0.6, 0.7)),
    ('D1', 'dark', 'File:Mountainous landscape at dusk (Unsplash).jpg', (0.6, 0.5)),
    ('D2', 'dark', 'File:Mountain silhouette at dusk (Unsplash).jpg', (0.45, 0.55)),
    ('D3', 'dark', 'File:Shooting stars over Annapurna mountains (Unsplash).jpg', (0.45, 0.66)),
    ('D4', 'dark', 'File:Silverthorne peak at dusk (Unsplash).jpg', (0.7, 0.75)),
    ('D5', 'dark', 'File:Milky Way Lake Mountains (Unsplash).jpg', (0.68, 0.45)),
]
SIZES = {'lg': (2400, 1350), 'md': (1600, 1000), 'sm': (750, 1000)}
# Text regions (fractions of the crop) where the landing hero puts its centred text block; the scrim (DS-25) is a
# vertical band at full strength over 28–72 % of the height, so these stay inside it.
REGIONS = {'lg': (0.15, 0.3, 0.85, 0.7), 'md': (0.1, 0.3, 0.9, 0.7), 'sm': (0.0, 0.3, 1.0, 0.7)}
THEME = {  # page colour (scrim), weakest text colour on the hero
    'light': {'scrim': (246, 247, 249), 'text': (75, 85, 101)},    # --cs-bg / --cs-text-muted
    'dark': {'scrim': (11, 17, 28), 'text': (203, 213, 225)},      # --cs-bg / --cs-text-inverse-muted
}
BUDGET = {'sm': 60 * 1024, 'lg': 180 * 1024}
MIN_RATIO = 4.5


def api(params):
    url = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({**params, 'format': 'json'})
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30) as r:
        return json.load(r)


def check_licences():
    """Commons extmetadata for every title; returns {title: info} or exits on any non-CC0 answer."""
    titles = [t for _, _, t, _ in IMAGES]
    data = api({'action': 'query', 'titles': '|'.join(titles), 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata'})
    pages = {p['title']: p for p in data['query']['pages'].values()}
    normalized = {n['from']: n['to'] for n in data['query'].get('normalized', [])}
    out, problems = {}, []
    for title in titles:
        page = pages.get(normalized.get(title, title))
        if not page or 'imageinfo' not in page:
            problems.append(f'{title}: not found')
            continue
        info = page['imageinfo'][0]
        meta = {k: v.get('value', '') for k, v in info['extmetadata'].items()}
        ok = (meta.get('LicenseShortName') == 'CC0' and meta.get('AttributionRequired', '').lower() == 'false'
              and not meta.get('Restrictions'))
        if not ok:
            problems.append(f"{title}: {meta.get('LicenseShortName')} attribution={meta.get('AttributionRequired')} "
                            f"restrictions={meta.get('Restrictions')!r}")
        out[title] = {'url': info['url'], 'page': info['descriptionurl'], 'size': f"{info['width']}x{info['height']}",
                      'author': strip_html(meta.get('Artist', '')), 'credit': first_url(strip_html(meta.get('Credit', '')))}
    if problems:
        sys.exit('Licence check failed:\n  ' + '\n  '.join(problems))
    return out


def first_url(text):
    import re
    match = re.search(r'https?://\S+', text)
    return match.group(0) if match else ''


def strip_html(text):
    import re
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', text)).strip()


def download(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r:
                dest.write_bytes(r.read())
            return
        except Exception:  # noqa: BLE001 — Commons rate-limits bursts; back off and retry
            time.sleep(5 * (attempt + 1))
    sys.exit(f'Could not download {url}')


def crop(img, size, focal):
    tw, th = size
    w, h = img.size
    scale = max(tw / w, th / h)
    rw, rh = round(w * scale), round(h * scale)
    img = img.resize((rw, rh), Image.LANCZOS)
    left = min(max(0, round(focal[0] * rw - tw / 2)), rw - tw)
    top = min(max(0, round(focal[1] * rh - th / 2)), rh - th)
    return img.crop((left, top, left + tw, top + th))


def grade(img, theme):
    """A gentle pull toward the palette: Daylight highlights a touch warmer (Dawn), Night shadows a touch bluer (Core)."""
    r, g, b = img.split()
    if theme == 'light':
        r = r.point(lambda v: min(255, round(v + 6 * (v / 255) ** 2)))
        b = b.point(lambda v: round(v - 4 * (v / 255) ** 2))
    else:
        b = b.point(lambda v: min(255, round(v + 8 * (1 - v / 255) ** 2)))
        r = r.point(lambda v: round(v - 3 * (1 - v / 255) ** 2))
    return ImageEnhance.Color(Image.merge('RGB', (r, g, b))).enhance(0.96)


def luminance(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def worst_pixel(img, region, theme):
    w, h = img.size
    box = (round(region[0] * w), round(region[1] * h), round(region[2] * w), round(region[3] * h))
    px = sorted(img.crop(box).resize((200, 120)).getdata(), key=luminance)
    k = max(0, round(len(px) * 0.005))
    return px[k] if theme == 'light' else px[-1 - k]   # darkest for dark text, brightest for light text


def scrim_for(pixel, theme):
    s, t = THEME[theme]['scrim'], THEME[theme]['text']
    for step in range(0, 101):
        a = step / 100
        mixed = tuple(round(a * sc + (1 - a) * pc) for sc, pc in zip(s, pixel))
        if ratio(t, mixed) >= MIN_RATIO + 0.05:
            return round(min(1, a + 0.05), 2)     # 0.05 margin for encoder drift
    return 1.0


def encode(img, base):
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / 'x.png'
        img.save(png)
        size = base.name.rsplit('-', 1)[-1]
        q = {'sm': 50, 'md': 52, 'lg': 50}[size]
        subprocess.run(['avifenc', '-q', str(q), '-s', '4', str(png), f'{base}.avif'], check=True, capture_output=True)
        subprocess.run(['cwebp', '-quiet', '-q', '70', str(png), '-o', f'{base}.webp'], check=True)
        if size == 'md':
            img.save(f'{base}.jpg', quality=78, optimize=True, progressive=True)
        # Keep within budget: lower quality step by step if a file is too big.
        while size in BUDGET and Path(f'{base}.avif').stat().st_size > BUDGET[size] and q > 20:
            q -= 5
            subprocess.run(['avifenc', '-q', str(q), '-s', '4', str(png), f'{base}.avif'], check=True, capture_output=True)


def main():
    licences = check_licences()
    print(f'licences: {len(licences)} files CC0, no attribution required, no restrictions')
    if '--check' in sys.argv:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for image_id, theme, title, focal in IMAGES:
        info = licences[title]
        src = CACHE / f'{image_id}{Path(urllib.parse.urlparse(info["url"]).path).suffix.lower()}'
        download(info['url'], src)
        original = Image.open(src).convert('RGB')
        scrims, worst = {}, {}
        for size, dims in SIZES.items():
            img = grade(crop(original, dims, focal), theme)
            encode(img, OUT / f'{image_id}-{size}')
            px = worst_pixel(img, REGIONS[size], theme)
            worst[size] = '#%02X%02X%02X' % px
            scrims[size] = scrim_for(px, theme)
        entries.append({'id': image_id, 'theme': theme, 'focal': list(focal), 'scrim': max(scrims.values()),
                        'worst': worst, 'author': info['author'], 'commons': info['page'], 'source': info['credit']})
        print(image_id, theme, 'scrim', max(scrims.values()), {s: (OUT / f'{image_id}-{s}.avif').stat().st_size // 1024 for s in SIZES})
    write_manifest(entries)
    write_doc(entries)


def write_manifest(entries):
    rows = ',\n'.join(
        f"  {{ id: '{e['id']}', theme: '{e['theme']}', focal: [{e['focal'][0]}, {e['focal'][1]}], scrim: {e['scrim']}, "
        f"worst: {json.dumps(e['worst'])} }}" for e in entries)
    MANIFEST.write_text(f"""// Generated by scripts/build-hero.py (DS-16): do not edit by hand.
// Hero images per theme for the random selector (DS-25). Files: /img/hero/<id>-<lg|md|sm>.<avif|webp> (+ <id>-md.jpg).
// focal: object-position as fractions; scrim: alpha of the theme's page colour over the text region so the weakest
// hero text reaches 4.5:1 against `worst` (the brightest / darkest 0.5 % of pixels there, per crop).
// Licences: docs/licences/images.md (all CC0 1.0, verified with the Wikimedia Commons API).
export const HERO_SIZES = ['sm', 'md', 'lg'];

export const HERO_IMAGES = [
{rows},
];

export const heroImagesFor = (theme) => HERO_IMAGES.filter((image) => image.theme === theme);
""")


def write_doc(entries):
    DOC.parent.mkdir(parents=True, exist_ok=True)
    lines = ['# Image licences', '',
             f'Landing hero photos (DS-16). Every file is **CC0 1.0** (public domain dedication): no attribution required, '
             f'no restrictions. Licence checked with the Wikimedia Commons API (`extmetadata`: `LicenseShortName`, '
             f'`AttributionRequired`, `Restrictions`) on **{date.today().isoformat()}** by `scripts/build-hero.py`, which '
             f'repeats the check on every build. Credit is given voluntarily.', '',
             '| Image | Theme | Author | Commons page | Original source | Licence |', '|---|---|---|---|---|---|']
    for e in entries:
        lines.append(f"| `{e['id']}` | {'Daylight' if e['theme'] == 'light' else 'Night'} | {e['author'] or '—'} | "
                     f"[Commons]({e['commons']}) | {e['source'] or '—'} | CC0 1.0 |")
    DOC.write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
