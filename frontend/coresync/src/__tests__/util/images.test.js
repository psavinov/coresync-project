import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { HERO_IMAGES, HERO_SIZES, heroImagesFor } from '../../landing/heroImages';
import { contrastRatio } from '../../styles/contrast';

const ROOT = resolve(__dirname, '../../..');
const CSS = readFileSync(resolve(ROOT, 'src/landing/landing.module.css'), 'utf8');
const file = (name) => resolve(ROOT, 'public/img/hero', name);

describe('optimised landing images (I-09.14)', () => {
  test('every image the CSS references exists', () => {
    const urls = [...CSS.matchAll(/url\((\/img\/[^)]+)\)/g)].map(([, url]) => url);
    expect(urls.length).toBeGreaterThan(5);
    urls.forEach((url) => expect(existsSync(resolve(ROOT, `public${url}`))).toBe(true));
  });

  test('the hero offers AVIF and WebP via image-set, with a phone-sized portrait variant', () => {
    for (const size of HERO_SIZES) {
      expect(CSS).toContain(`url(/img/hero/D1-${size}.avif) type("image/avif"), url(/img/hero/D1-${size}.webp) type("image/webp")`);
    }
    expect(CSS).toMatch(/@media \(max-width: 767px\) {\s*\.main {\s*background-image: image-set\(url\(\/img\/hero\/D1-sm\.avif\)/);
  });
});

describe('hero image sets (DS-16)', () => {
  test('5 Daylight and 5 Night images, each with every size in AVIF and WebP, and a JPEG fallback', () => {
    expect(heroImagesFor('light')).toHaveLength(5);
    expect(heroImagesFor('dark')).toHaveLength(5);
    for (const { id } of HERO_IMAGES) {
      for (const size of HERO_SIZES) {
        for (const ext of ['avif', 'webp']) expect(existsSync(file(`${id}-${size}.${ext}`))).toBe(true);
      }
      expect(existsSync(file(`${id}-md.jpg`))).toBe(true);
    }
    expect(readdirSync(resolve(ROOT, 'public/img')).filter((f) => /^hero-bg/.test(f))).toEqual([]);   // the old photo is gone
  });

  test('budgets: phone AVIF <= 60 KB, large AVIF <= 180 KB', () => {
    for (const { id } of HERO_IMAGES) {
      expect([id, statSync(file(`${id}-sm.avif`)).size <= 60 * 1024]).toEqual([id, true]);
      expect([id, statSync(file(`${id}-lg.avif`)).size <= 180 * 1024]).toEqual([id, true]);
    }
  });

  test('with its scrim, every crop keeps the weakest hero text >= 4.5:1 at the worst spot of the text region', () => {
    const SCRIM = { light: [246, 247, 249], dark: [11, 17, 28] };          // --cs-bg per theme
    const TEXT = { light: '#4B5565', dark: '#CBD5E1' };                   // muted text on the hero per theme
    const hex = (rgb) => `#${rgb.map((c) => Math.round(c).toString(16).padStart(2, '0')).join('')}`;
    for (const { id, theme, scrim, worst } of HERO_IMAGES) {
      for (const size of HERO_SIZES) {
        const pixel = [1, 3, 5].map((i) => parseInt(worst[size].slice(i, i + 2), 16));
        const mixed = hex(pixel.map((c, i) => scrim * SCRIM[theme][i] + (1 - scrim) * c));
        expect([id, size, contrastRatio(TEXT[theme], mixed) >= 4.5]).toEqual([id, size, true]);
      }
    }
  });

  test('every image is in the licence record as CC0', () => {
    const doc = readFileSync(resolve(ROOT, 'docs/licences/images.md'), 'utf8');
    for (const { id } of HERO_IMAGES) expect(doc).toMatch(new RegExp(`\\| \`${id}\` \\|[^\\n]*\\| CC0 1\\.0 \\|`));
  });
});
