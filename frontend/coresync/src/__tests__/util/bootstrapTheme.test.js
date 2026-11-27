import { readFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseTokens } from '../../styles/contrast';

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
