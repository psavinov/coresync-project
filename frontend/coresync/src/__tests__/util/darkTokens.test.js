import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { PAIRS, checkPairs, parseThemes, scrimWorstCase } from '../../styles/contrast';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');
const CSS = read('src/styles/tokens.css');
const { light, dark } = parseThemes(CSS);
const darkBlock = CSS.slice(CSS.indexOf('[data-bs-theme="dark"]'));

describe('photo scrims (I-04.20)', () => {
  test('white header and hero text stay >= 4.5:1 over the scrim even on a white part of the photo, in both themes', () => {
    const lightScrim = CSS.slice(0, CSS.indexOf('[data-bs-theme="dark"] {')).match(/--cs-overlay:\s*(rgba\([^)]*\))/)[1];
    const darkScrim = CSS.slice(CSS.indexOf('[data-bs-theme="dark"] {')).match(/--cs-overlay:\s*(rgba\([^)]*\))/)[1];
    expect(scrimWorstCase(lightScrim)).toBeGreaterThanOrEqual(4.5);
    expect(scrimWorstCase(darkScrim)).toBeGreaterThanOrEqual(4.5);
    expect(scrimWorstCase('rgba(15, 23, 42, 0.5)')).toBeLessThan(4.5);        // the check can fail
  });
});

describe('dark tokens: CoreSync Night (I-09.16)', () => {
  test('every token pair passes in the dark theme (text AA on bg, surface and surface-2)', () => {
    expect(checkPairs(dark).filter((r) => !r.ok)).toEqual([]);
    const text = PAIRS.filter((p) => p.min === 4.5 && ['cs-bg', 'cs-surface'].includes(p.bg));
    expect(text.length).toBeGreaterThanOrEqual(20);
  });

  test('every light colour token has its own dark value (except fixed white)', () => {
    // Up to the real dark block (the header comment also mentions the selector); primitive ramps are theme-free (DS-04).
    const colourTokens = [...CSS.slice(0, CSS.indexOf('@media screen')).matchAll(/--(cs-[a-z0-9-]+):\s*(#|rgba?\(|0 )/g)]
      .map(([, name]) => name).filter((name) => name !== 'cs-white' && !/^cs-(core|dawn|sync|ink)-\d/.test(name));
    expect(colourTokens.length).toBeGreaterThan(30);
    const missing = colourTokens.filter((name) => !new RegExp(`--${name}:`).test(darkBlock));
    expect(missing).toEqual([]);
  });

  test('dark values follow Night v2 (DS-05, Design-System.md §2.2)', () => {
    expect(dark).toMatchObject({
      'cs-bg': '#0B111C', 'cs-surface': '#141C2B', 'cs-surface-2': '#1C2638', 'cs-text': '#E6EAF0',
      'cs-text-muted': '#9AA5B6', 'cs-primary': '#6EA8FF', 'cs-on-primary': '#0B111C', 'cs-border-strong': '#667185',
    });
    expect(light['cs-bg']).toBe('#F6F7F9');          // the light theme is untouched by the dark block
    expect(darkBlock).toMatch(/color-scheme:\s*dark/);
  });

  test('Bootstrap colour-mode variables are driven by the tokens', () => {
    for (const v of ['--bs-body-bg: var(--cs-bg)', '--bs-body-color: var(--cs-text)', '--bs-border-color: var(--cs-border)',
      '--bs-primary: var(--cs-primary)', '--bs-link-color: var(--cs-primary)', '--bs-tertiary-bg: var(--cs-surface-2)']) {
      expect(darkBlock).toContain(v);
    }
    const vendor = read('src/styles/vendor.css');
    // DS-10: one token-driven rule per variant serves both themes.
    expect(vendor).toMatch(/\.btn-primary { --cs-btn-fill: var\(--cs-primary\);/);
    expect(vendor).toMatch(/\.btn-primary,\s*\.btn-danger,[^{]*{[^}]*--bs-btn-color: var\(--cs-on-primary\)[^}]*--bs-btn-bg: var\(--cs-btn-fill\)/);
  });

  test('page and panel surfaces use surface tokens, not fixed white', () => {
    expect(read('src/styles/base.css')).toMatch(/body {[^}]*background: var\(--cs-surface\)/);
    expect(read('src/landing/landing.module.css')).not.toMatch(/\.about[^{]*{[^}]*background: var\(--cs-white\)/);
  });
});
