import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createInstance } from 'i18next';
import { PSEUDO_ENABLED, SELECTABLE_LANGUAGES } from '../../i18n';
import { PSEUDO_LANGUAGE, pseudoBundle, pseudoLocalize } from '../../i18n-dev/pseudo';
import { pseudoLeaks } from '../../../scripts/check-no-pseudo.mjs';

describe('pseudo-locale en-XA (I-01.18)', () => {
  test('accents letters, brackets the text and pads it by about 40 %', () => {
    expect(pseudoLocalize('Save')).toBe('[Ŝàṽé ~~]');
    const long = pseudoLocalize('Add a value to your plan');
    expect(long.startsWith('[Àďď à ṽàľüé')).toBe(true);
    expect(long.length).toBeGreaterThanOrEqual(Math.round('Add a value to your plan'.length * 1.4));
  });

  test('placeholders, <Trans> tags and HTML-ish tags survive, so interpolation still works', async () => {
    expect(pseudoLocalize('Deleted {{title}}.')).toBe('[Ďéľéţéď {{title}}. ~~~~]');
    expect(pseudoLocalize('Try <0>{{suggestion}}</0>.')).toContain('<0>{{suggestion}}</0>');
    expect(pseudoLocalize('Sent to <strong>{{email}}</strong>.')).toContain('<strong>{{email}}</strong>');
    const pseudo = createInstance();
    await pseudo.init({ lng: PSEUDO_LANGUAGE, fallbackLng: false, initImmediate: false,
      resources: { [PSEUDO_LANGUAGE]: { canvas: pseudoBundle({ goal: { count_one: '{{count}} goal', count_other: '{{count}} goals' } }) } } });
    expect(pseudo.t('canvas:goal.count', { count: 3 })).toBe('[{{count}} ĝöàľš ~~]'.replace('{{count}}', '3'));
  });

  test('pseudoBundle converts nested catalogues and leaves non-strings alone', () => {
    expect(pseudoBundle({ a: { b: 'Hi' }, n: 3, list: ['Ok'] })).toEqual({ a: { b: '[Ĥí ~]' }, n: 3, list: ['[Öķ ~]'] });
  });

  test('not selectable in tests or production; the post-build guard catches a leak', () => {
    expect(PSEUDO_ENABLED).toBe(false);
    expect(SELECTABLE_LANGUAGES).toEqual(['en', 'ru', 'es']);
    const dir = mkdtempSync(join(tmpdir(), 'build-'));
    mkdirSync(join(dir, 'assets'));
    writeFileSync(join(dir, 'assets', 'ok.js'), 'const x = "en-XA";');
    expect(pseudoLeaks(dir)).toEqual([]);
    writeFileSync(join(dir, 'assets', 'bad.js'), 'function pseudoLocalize(){}');
    expect(pseudoLeaks(dir)).toEqual(['bad.js']);
    writeFileSync(join(dir, 'assets', 'gallery.js'), 'className:"cs-design-gallery"');   // DS-09
    expect(pseudoLeaks(dir)).toEqual(['bad.js', 'gallery.js']);
    rmSync(dir, { recursive: true, force: true });
  });
});

test('long strings get breakable padding (I-01.19): no run of more than 8 tildes', () => {
  const out = pseudoLocalize('word '.repeat(60).trim());
  expect(out).not.toMatch(/~{9}/);
  expect((out.match(/~/g) || []).length).toBe(Math.round(299 * 0.4));
});
