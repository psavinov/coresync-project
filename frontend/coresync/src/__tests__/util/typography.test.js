import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { APP_CSS } from '../../test-utils/appCss';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');
const FONTS = read('src/styles/fonts.css');

describe('typography (I-09.09)', () => {
  test('Inter Variable is self-hosted with Latin and Cyrillic subsets and font-display: swap', () => {
    for (const subset of ['latin', 'latin-ext', 'cyrillic', 'cyrillic-ext']) {
      expect(FONTS).toContain(`@fontsource-variable/inter/files/inter-${subset}-wght-normal.woff2`);
    }
    const faces = FONTS.replace(/\/\*[\s\S]*?\*\//g, '').match(/@font-face\s*{[^}]*}/g);
    expect(faces).toHaveLength(4);
    faces.forEach((face) => expect(face).toContain('font-display: swap'));
    expect(FONTS).toMatch(/unicode-range:[^;]*U\+0400-045F/);          // Russian
    expect(FONTS).toMatch(/font-weight: 100 900/);
  });

  test('no external font requests anywhere (GDPR)', () => {
    const sources = ['index.html', 'src/styles/fonts.css', 'src/styles/base.css', 'src/styles/tokens.css',
      'src/styles/bootstrap.scss', ...APP_CSS];
    for (const file of sources) {
      expect(read(file)).not.toMatch(/fonts\.googleapis|fonts\.gstatic|use\.typekit|cdn\./i);
    }
    expect(existsSync(resolve(ROOT, 'public/css/fonts.css'))).toBe(false);
  });

  test('body and headings use the Inter token; no leftover template fonts', () => {
    expect(read('src/styles/base.css')).toMatch(/body\s*{[^}]*font-family:\s*var\(--cs-font-sans\)/);
    APP_CSS.forEach((file) => expect(read(file)).not.toMatch(/Poppins|Open Sans|font-family:\s*-apple-system/));
    expect(read('src/styles/tokens.css')).toMatch(/--cs-font-sans:\s*"Inter Variable"/);
    expect(read('src/styles/bootstrap.scss')).toMatch(/\$font-family-sans-serif:\s*"Inter Variable"/);
  });

  test('type scale v2 (DS-07): rem steps, 1.5 body / 1.25 heading line height, 650 headings', () => {
    const tokens = read('src/styles/tokens.css');
    const rem = (name) => parseFloat(tokens.match(new RegExp(`--cs-text-${name}:\\s*([\\d.]+)rem`))[1]);
    expect(['xs', 'sm', 'base', 'md', 'lg', 'xl', '2xl', '3xl', 'display'].map(rem))
      .toEqual([0.8125, 0.875, 1, 1.125, 1.25, 1.5, 1.875, 2.375, 3]);
    expect(tokens).toMatch(/--cs-leading-body:\s*1\.5/);
    expect(tokens).toMatch(/--cs-leading-heading:\s*1\.25/);
    expect(tokens).toMatch(/--cs-heading-weight:\s*650/);
    const scss = read('src/styles/bootstrap.scss');
    expect(scss).toMatch(/\$h1-font-size:\s*2\.375rem/);
    expect(scss).toMatch(/\$h6-font-size:\s*1rem/);
    expect(scss).toMatch(/\$enable-rfs:\s*false/);
  });

  test('below 640 px the top of the scale steps down; body text never does', () => {
    const tokens = read('src/styles/tokens.css');
    const small = tokens.match(/@media \(max-width: 639\.98px\)\s*{\s*:root\s*{([^}]*)}/)[1];
    expect(small).toMatch(/--cs-h1:\s*1\.875rem/);
    expect(small).toMatch(/--cs-h2:\s*1\.5rem/);
    expect(small).toMatch(/--cs-display:\s*2\.25rem/);
    expect(small).not.toMatch(/--cs-text-(base|sm)/);
    expect(read('src/styles/base.css')).toMatch(/h1, \.h1 {\s*font-size: var\(--cs-h1\)/);
  });

  test('sentence case everywhere: all-caps only for the overline style (DS-02 D5)', () => {
    const offenders = APP_CSS.filter((file) => /text-transform:\s*uppercase/.test(read(file).replace(/\.cs-overline\s*{[^}]*}|\.sidebar-heading\s*{[^}]*}/g, '')));
    expect(offenders).toEqual([]);
  });

  test('scores use tabular numbers', () => {
    expect(read('src/styles/base.css')).toMatch(/\.tabular-nums[^{]*{[^}]*font-variant-numeric:\s*tabular-nums/);
  });

  test('the Latin file is preloaded by the build', () => {
    expect(read('vite.config.js')).toMatch(/rel="preload" as="font" type="font\/woff2"/);
  });
});
