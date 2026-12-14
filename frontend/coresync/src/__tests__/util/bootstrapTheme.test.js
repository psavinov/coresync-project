import { readFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseThemes, parseTokens } from '../../styles/contrast';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');
const SCSS = read('src/styles/bootstrap.scss');
const TOKENS = parseTokens(read('src/styles/tokens.css'));

// Sass variables are compile-time, so their hex values must mirror tokens.css.
const MIRRORS = {
  primary: 'cs-primary', success: 'cs-success', danger: 'cs-danger', info: 'cs-info', warning: 'cs-accent',
  'body-color': 'cs-text', 'body-secondary-color': 'cs-text-muted', 'link-hover-color': 'cs-primary-hover',
  'border-color': 'cs-border', 'input-border-color': 'cs-border-strong',
};

describe('Bootstrap from npm (I-09.05)', () => {
  test.each(Object.entries(MIRRORS))('$%s mirrors --%s', (variable, token) => {
    const match = SCSS.match(new RegExp(`^\\$${variable}:\\s*(#[0-9A-Fa-f]{6})`, 'm'));
    expect(match).not.toBeNull();
    expect(match[1].toUpperCase()).toBe(TOKENS[token].toUpperCase());
  });

  test('Bootstrap is imported selectively (no full bootstrap.scss)', () => {
    expect(SCSS).not.toMatch(/@import\s+"bootstrap\/scss\/bootstrap"/);
    for (const part of ['reboot', 'buttons', 'forms', 'modal', 'alert', 'tooltip', 'popover', 'spinners']) {
      expect(SCSS).toContain(`bootstrap/scss/${part}"`);
    }
    for (const part of ['carousel', 'offcanvas', 'placeholders', 'pagination', 'accordion', 'breadcrumb', 'card', 'badge']) {
      expect(SCSS).not.toContain(`bootstrap/scss/${part}"`);
    }
  });

  test('the static Bootstrap CSS is no longer linked or shipped', () => {
    expect(read('index.html')).not.toMatch(/bootstrap\.min\.css/);
    expect(existsSync(resolve(ROOT, 'public/css/bootstrap.min.css'))).toBe(false);
  });

  test('cascade order: Bootstrap < tokens < base < vendor < utilities', () => {
    const index = read('src/index.js');
    const order = ['bootstrap.scss', 'tokens.css', 'base.css', 'vendor.css', 'utilities.css'].map((f) => index.indexOf(f));
    expect(order.every((i) => i > -1)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
  });

  test('bootstrap is a pinned npm dependency', () => {
    const pkg = JSON.parse(read('package.json'));
    expect(pkg.dependencies.bootstrap).toMatch(/^\^?5\.3\.\d+$/);
    expect(pkg.devDependencies?.sass ?? pkg.dependencies?.sass).toBeDefined();
  });
});

describe('Bootstrap runtime variables follow the tokens in both themes (DS-04/05/09)', () => {
  const CSS = read('src/styles/tokens.css');
  const light = CSS.slice(CSS.indexOf(':root,\n[data-bs-theme="light"]'), CSS.indexOf('/* Page gutter'));
  const dark = CSS.match(/\[data-bs-theme="dark"\]\s*{([\s\S]*?)}/)[1];
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(', ');

  test('link rgb triplets match the primary tokens', () => {
    const tokens = parseTokens(CSS);
    expect(light).toContain(`--bs-link-color-rgb: ${rgb(tokens['cs-primary'])};`);
    expect(light).toContain(`--bs-link-hover-color-rgb: ${rgb(tokens['cs-primary-hover'])};`);
  });

  test('Night status utilities (.text-danger, .bg-success…) get the Night colours', () => {
    const night = parseThemes(CSS).dark;
    for (const [bs, cs] of [['primary', 'cs-primary'], ['success', 'cs-success'], ['danger', 'cs-danger'], ['info', 'cs-info'], ['warning', 'cs-accent']]) {
      expect(dark).toContain(`--bs-${bs}-rgb: ${rgb(night[cs])};`);
    }
  });

  test.each(['info', 'success', 'danger', 'warning'])('%s alerts and code text use tokens in light and dark', (status) => {
    for (const block of [light, dark]) {
      expect(block).toMatch(new RegExp(`--bs-${status}-bg-subtle: var\\(--cs-${status}-bg\\)`));
      expect(block).toMatch(new RegExp(`--bs-${status}-border-subtle: var\\(--cs-border\\)`));
      expect(block).toContain('--bs-code-color: var(--cs-text);');
    }
  });
  test('text-bg-* helpers take the on-colour tokens, so Night badges keep contrast (DS-25 a11y run)', () => {
    const vendor = readFileSync(resolve(__dirname, '../../styles/vendor.css'), 'utf8');
    expect(vendor).toMatch(/\.text-bg-primary,\s*\.text-bg-success,\s*\.text-bg-danger,\s*\.text-bg-info {\s*color: var\(--cs-on-primary\) !important;/);
    expect(vendor).toMatch(/\.text-bg-warning {\s*color: var\(--cs-on-accent\) !important;/);
  });
});
