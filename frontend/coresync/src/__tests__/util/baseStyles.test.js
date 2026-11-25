import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { contrastRatio, parseTokens } from '../../styles/contrast';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const BASE = read('src/styles/base.css');
const TOKENS = read('src/styles/tokens.css');
const APP_CSS = ['src/styles/legacy/style.css', 'src/styles/legacy/index.css'];

describe('base styles (I-09.04)', () => {
  test('one global :focus-visible ring from the focus token', () => {
    expect(BASE).toMatch(/:focus-visible\s*{[^}]*box-shadow:\s*var\(--cs-focus-ring\)/);
    expect(BASE).toMatch(/:focus-visible\s*{[^}]*outline:\s*2px solid transparent/);   // survives forced-colors
    expect(TOKENS).toMatch(/--cs-focus-ring:\s*0 0 0 1px #FFFFFF, 0 0 0 4px #0A94F5/);
  });

  test('the ring edge is >= 3:1 against page and surface backgrounds', () => {
    const tokens = parseTokens(read('src/styles/tokens.css'));
    expect(contrastRatio('#0A94F5', tokens['cs-surface'])).toBeGreaterThanOrEqual(3);
    expect(contrastRatio('#0A94F5', tokens['cs-bg'])).toBeGreaterThanOrEqual(3);
  });

  test.each(APP_CSS)('no outline removal without a :focus-visible replacement in %s', (file) => {
    expect(read(file)).not.toMatch(/outline:\s*(none|0)\b/);
  });

  test('forced-colors keeps a visible focus indicator and swatch borders', () => {
    const block = BASE.slice(BASE.indexOf('@media (forced-colors: active)'));
    expect(block).toMatch(/:focus-visible\s*{[^}]*outline:\s*3px solid Highlight/);
    expect(block).toMatch(/\.color-swatch/);
  });

  test('prefers-reduced-motion disables animations, transitions and smooth scrolling', () => {
    const block = BASE.slice(BASE.indexOf('@media (prefers-reduced-motion: reduce)'));
    for (const rule of ['animation-duration', 'transition-duration', 'scroll-behavior: auto']) {
      expect(block).toContain(rule);
    }
  });

  test('base.css is loaded after the tokens', () => {
    const index = readFileSync(resolve(ROOT, 'src/index.js'), 'utf8');
    expect(index.indexOf('tokens.css')).toBeGreaterThan(-1);
    expect(index.indexOf('base.css')).toBeGreaterThan(index.indexOf('tokens.css'));
  });
});
