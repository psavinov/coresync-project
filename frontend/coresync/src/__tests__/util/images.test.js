import { existsSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';

const ROOT = resolve(__dirname, '../../..');
const CSS = readFileSync(resolve(ROOT, 'src/styles/legacy/style.css'), 'utf8');

describe('optimised landing images (I-09.14)', () => {
  test('every image the CSS references exists', () => {
    const urls = [...CSS.matchAll(/url\((\/img\/[^)]+)\)/g)].map(([, url]) => url);
    expect(urls.length).toBeGreaterThan(10);
    urls.forEach((url) => expect(existsSync(resolve(ROOT, `public${url}`))).toBe(true));
  });

  test('backgrounds offer AVIF and WebP via image-set, with a phone-sized variant', () => {
    for (const name of ['hero-bg', 'call-to-action-bg']) {
      for (const size of ['sm', 'md', 'lg']) {
        expect(CSS).toContain(`url(/img/${name}-${size}.avif) type("image/avif"), url(/img/${name}-${size}.webp) type("image/webp")`);
      }
    }
    expect(CSS).toMatch(/@media \(max-width: 767px\) {\s*#main {\s*background-image: image-set\(url\(\/img\/hero-bg-sm\.avif\)/);
  });

  test('hero on a 375 px viewport is at most 60 KB in either modern format', () => {
    for (const ext of ['avif', 'webp']) {
      expect(statSync(resolve(ROOT, `public/img/hero-bg-sm.${ext}`)).size).toBeLessThanOrEqual(60 * 1024);
    }
  });
});
