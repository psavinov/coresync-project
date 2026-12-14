import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');
const TOKENS = read('src/styles/tokens.css');
const token = (name) => TOKENS.match(new RegExp(`--cs-${name}:\\s*([^;]+);`))?.[1].trim();

describe('space, shape, elevation and motion tokens (DS-08)', () => {
  test('radius per component type: 6 / 10 / 12 / 16 / pill', () => {
    expect(['sm', 'md', 'lg', 'xl', 'pill'].map((n) => token(`radius-${n}`))).toEqual(['6px', '10px', '12px', '16px', '999px']);
    const scss = read('src/styles/bootstrap.scss');
    expect(scss).toMatch(/\$border-radius:\s*0\.625rem/);
    expect(scss).toMatch(/\$modal-content-border-radius:\s*1rem/);
  });

  test('motion: 120 / 200 / 280 ms with one easing curve; reduced motion switches transitions off', () => {
    expect([token('duration-fast'), token('duration-base'), token('duration-slow')]).toEqual(['120ms', '200ms', '280ms']);
    expect(token('ease')).toBe('cubic-bezier(0.2, 0.8, 0.2, 1)');
    expect(read('src/styles/base.css')).toMatch(/prefers-reduced-motion: reduce\)\s*{[\s\S]*?transition-duration: 0\.01ms !important/);
  });

  test('space scale ends at 64 px; gutters 16 / 24 / 32 px; containers 1120 / 1200 px; notch insets', () => {
    expect(token('space-8')).toBe('4rem');
    expect(token('gutter')).toBe('1rem');
    expect(TOKENS).toMatch(/min-width: 768px\)\s*{\s*:root { --cs-gutter: 1\.5rem; }/);
    expect(TOKENS).toMatch(/min-width: 1024px\)\s*{\s*:root { --cs-gutter: 2rem; }/);
    expect([token('container-app'), token('container-marketing')]).toEqual(['70rem', '75rem']);
    expect(token('safe-bottom')).toBe('env(safe-area-inset-bottom, 0px)');
  });

  test('Night elevation is surface tone first: the smallest shadow is gone', () => {
    const dark = TOKENS.match(/\[data-bs-theme="dark"\]\s*{([\s\S]*?)}/)[1];
    expect(dark).toMatch(/--cs-shadow-sm:\s*none/);
  });
});
