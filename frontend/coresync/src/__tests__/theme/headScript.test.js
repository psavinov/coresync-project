import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { THEME_HEAD_SCRIPT, THEME_SCRIPT_CSP_HASH, THEME_STORAGE_KEY } from '../../theme/headScript';

const HTML = readFileSync(resolve(__dirname, '../../../index.html'), 'utf8');
const root = document.documentElement;

function run({ stored, systemDark = false, storageThrows = false, noMatchMedia = false } = {}) {
  root.removeAttribute('data-bs-theme');
  root.removeAttribute('data-theme-pref');
  localStorage.clear();
  if (stored !== undefined) localStorage.setItem(THEME_STORAGE_KEY, stored);
  const getItem = vi.spyOn(Storage.prototype, 'getItem');
  if (storageThrows) getItem.mockImplementation(() => { throw new Error('denied'); });
  const original = window.matchMedia;
  window.matchMedia = noMatchMedia ? undefined : vi.fn((query) => ({ matches: systemDark && query === '(prefers-color-scheme: dark)' }));
  try {
    // eslint-disable-next-line no-new-func
    new Function(THEME_HEAD_SCRIPT)();
  } finally {
    window.matchMedia = original;
    getItem.mockRestore();
  }
  return [root.getAttribute('data-bs-theme'), root.getAttribute('data-theme-pref')];
}

describe('no-FOUC theme head script (I-09.18)', () => {
  test.each([
    [{ stored: 'dark' }, ['dark', 'dark']],
    [{ stored: 'light', systemDark: true }, ['light', 'light']],
    [{ stored: 'system', systemDark: true }, ['dark', 'system']],
    [{ systemDark: false }, ['light', 'system']],
    [{ systemDark: true }, ['dark', 'system']],
    [{ stored: 'purple', systemDark: true }, ['dark', 'system']],
    [{ storageThrows: true, systemDark: true }, ['dark', 'system']],
    [{ noMatchMedia: true }, ['light', 'system']],
  ])('%j → %j', (input, expected) => {
    expect(run(input)).toEqual(expected);
  });

  test('index.html carries the same script, before stylesheets, icons and the app module', () => {
    const inline = HTML.match(/<script>([\s\S]*?)<\/script>/)[1];
    expect(inline).toBe(THEME_HEAD_SCRIPT);
    const head = HTML.slice(0, HTML.indexOf('</head>'));
    expect(head.indexOf('<script>')).toBeLessThan(head.search(/<link|<meta name="viewport"/));
    expect(HTML.indexOf('<script>')).toBeLessThan(HTML.indexOf('type="module"'));
  });

  test('the documented CSP hash matches the script', () => {
    const hash = `sha256-${createHash('sha256').update(THEME_HEAD_SCRIPT, 'utf8').digest('base64')}`;
    expect(THEME_SCRIPT_CSP_HASH).toBe(hash);
  });

  test('color-scheme and per-scheme theme-color metas', () => {
    expect(HTML).toContain('<meta name="color-scheme" content="light dark" />');
    expect(HTML).toContain('<meta name="theme-color" content="#F8FAFC" media="(prefers-color-scheme: light)" />');
    expect(HTML).toContain('<meta name="theme-color" content="#0F172A" media="(prefers-color-scheme: dark)" />');
  });
});
