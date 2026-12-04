/**
 * B-034: namespaces load lazily, and a screen's Suspense waits only for the namespaces its useTranslation() lists.
 * A key read from another namespace (`{ ns: 'settings' }`, `t('errors:…')`) shows as a raw key ("mfa.code",
 * "network") until something else happens to load it. Unit tests bundle every catalogue up front, so only this static
 * check catches it: each such namespace must be listed in the file's useTranslation() calls or preloaded.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { NAMESPACES, PRELOADED_NAMESPACES } from '../../i18n';

const SRC = resolve(__dirname, '../..');
const sourceFiles = (dir) => readdirSync(dir).flatMap((name) => {
  const path = join(dir, name);
  if (statSync(path).isDirectory()) return ['__tests__', 'locales', 'test-utils'].includes(name) ? [] : sourceFiles(path);
  return /\.js$/.test(name) ? [path] : [];
});
const NS = NAMESPACES.join('|');

/** Namespaces a file reads keys from (other than through its own default), and those its useTranslation() loads. */
export function namespaceUse(code) {
  const loaded = new Set();
  for (const [, args] of code.matchAll(/useTranslation\(([^)]*)\)/g)) {
    const names = [...args.matchAll(/['"]([\w-]+)['"]/g)].map((m) => m[1]);
    (names.length ? names : ['common']).forEach((n) => loaded.add(n));
  }
  const read = new Set();
  for (const [, ns] of code.matchAll(new RegExp(`ns:\\s*['"](${NS})['"]`, 'g'))) read.add(ns);
  for (const [, ns] of code.matchAll(new RegExp(`(?<![\\w.])t\\w*\\(\\s*[\`'"](${NS}):`, 'g'))) read.add(ns);
  const global = new Set([...code.matchAll(new RegExp(`\\bi18n(?:ext)?\\.t\\(\\s*[\`'"](${NS}):`, 'g'))].map((m) => m[1]));
  return { loaded, read, global };
}

test('every namespace a component reads is loaded by its useTranslation() or preloaded', () => {
  const problems = [];
  for (const file of sourceFiles(SRC)) {
    const { loaded, read, global } = namespaceUse(readFileSync(file, 'utf8'));
    const name = relative(SRC, file);
    read.forEach((ns) => { if (!loaded.has(ns) && !PRELOADED_NAMESPACES.includes(ns)) problems.push(`${name}: reads '${ns}' without loading it`); });
    global.forEach((ns) => { if (!PRELOADED_NAMESPACES.includes(ns)) problems.push(`${name}: i18n.t('${ns}:…') outside a component needs '${ns}' preloaded`); });
  }
  expect(problems).toEqual([]);
});

test('API error messages (global i18n.t) have their namespace preloaded', () => {
  expect(PRELOADED_NAMESPACES).toEqual(expect.arrayContaining(['common', 'errors']));
});

describe('the check catches problems (controls)', () => {
  test("Login's old code: settings keys with only 'auth' loaded", () => {
    const use = namespaceUse("const { t } = useTranslation('auth'); t('mfa.code', { ns: 'settings' })");
    expect([...use.read].filter((ns) => !use.loaded.has(ns))).toEqual(['settings']);
  });

  test('prefixed keys and global lookups', () => {
    const use = namespaceUse("const { t: tc } = useTranslation(); tc('report:score'); i18n.t('canvas:goal.title')");
    expect([...use.read]).toEqual(['report']);
    expect([...use.global]).toEqual(['canvas']);
    expect([...use.loaded]).toEqual(['common']);
  });
});
