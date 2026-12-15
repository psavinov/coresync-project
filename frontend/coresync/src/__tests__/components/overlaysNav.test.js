import { readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';

const SRC = resolve(__dirname, '../..');
const read = (f) => readFileSync(resolve(SRC, f), 'utf8');
const sources = (dir = SRC) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
  if (e.isDirectory()) return e.name === '__tests__' ? [] : sources(join(dir, e.name));
  return e.name.endsWith('.js') ? [join(dir, e.name)] : [];
});

describe('overlays and navigation (DS-14)', () => {
  test('header is surface-coloured with a hairline (D8); white only over the Night hero', () => {
    const css = read('components/Header.module.css');
    expect(css).toMatch(/\.header \{[^}]*background: var\(--cs-surface\);[^}]*border-bottom: 1px solid var\(--cs-border\)/);
    expect(css).not.toMatch(/overlay-strong\);\s*\}\s*\n\s*\.header \.logo/);
    // The transparent (Night hero) state, plus the mobile menu's close cross on its dark overlay (B-106).
    const header = css.replace(/\.nav-open \.menu-toggle \{[^}]*\}/, '');
    expect(header.match(/var\(--cs-white\)/g)).toHaveLength(2);
  });

  test('every dialog footer puts Cancel / Close first and the primary or danger action last', () => {
    const bad = [];
    for (const file of sources()) {
      const s = readFileSync(file, 'utf8');
      for (const m of s.matchAll(/<Modal\.Footer[^>]*>([\s\S]*?)<\/Modal\.Footer>/g)) {
        for (const branch of m[1].split(/\)\s*:\s*\(/)) {   // `done ? (Close) : (Cancel, Save)`: check each branch
        const variants = [...branch.matchAll(/<(?:Button|AppButton)\b[^>]*?(?:variant=["{]'?([\w-]+)|type="submit")/g)]
          .map((b) => b[1] || 'primary');
        const last = variants.lastIndexOf('ghost');
        if (variants.some((v, i) => /primary|danger/.test(v) && v !== 'ghost-danger' && i < last)) bad.push(file.slice(SRC.length + 1));
        }
      }
    }
    expect(bad).toEqual([]);
  });

  test('menus, popovers and tooltips use the 10 px radius and elevation 2', () => {
    const css = read('styles/vendor.css');
    expect(css).toMatch(/--bs-dropdown-border-radius: var\(--cs-radius-md\)/);
    expect(css).toMatch(/\.popover \{[^}]*box-shadow: var\(--cs-shadow-md\)/);
    expect(css).toMatch(/--bs-tooltip-border-radius: var\(--cs-radius-md\)/);
  });
});
