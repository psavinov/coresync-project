/**
 * I-01.13: the i18n checks run on every `npm test`, so a missing RU key or a renamed placeholder fails the suite.
 */
import { loadCatalogues, missingKeys, parityProblems, unusedKeys, usedKeys } from '../../../scripts/i18n-check.mjs';

const catalogues = loadCatalogues();
const used = usedKeys();

test('every key used in code exists in the English catalogues', () => {
  expect(missingKeys(catalogues, used)).toEqual([]);
  expect(used.keys.size).toBeGreaterThan(300);
});

test('every locale has the same keys and {{placeholders}} as English', () => {
  expect(parityProblems(catalogues)).toEqual([]);
});

describe('the checks catch problems (controls)', () => {
  const en = { canvas: { 'goal.count_one': '{{count}} goal', 'goal.count_other': '{{count}} goals', 'value.deleted': 'Deleted {{title}}.' } };

  test('a missing RU key fails', () => {
    expect(parityProblems({ en, ru: { canvas: { 'goal.count_one': '{{count}} цель' } } }))
      .toContain('ru/canvas: missing key value.deleted');
  });

  test('a renamed placeholder fails', () => {
    const ru = { canvas: { 'goal.count_one': '{{count}} цель', 'goal.count_few': '{{count}} цели', 'value.deleted': 'Удалено {{name}}.' } };
    expect(parityProblems({ en, ru })).toEqual(['ru/canvas: value.deleted has {{name}} but en has {{title}}']);
  });

  test('RU plural forms (_few, _many) are the same key, a missing file is reported', () => {
    const ru = { canvas: { 'goal.count_one': 'a', 'goal.count_few': 'b', 'goal.count_many': 'c', 'value.deleted': 'Удалено {{title}}.' } };
    expect(parityProblems({ en, ru })).toEqual([]);
    expect(parityProblems({ en, es: {} })).toEqual(['es/canvas.json is missing']);
  });

  test('a key used in code but missing from en is reported; unused keys are listed', () => {
    const fakeUsed = { keys: new Map([['canvas:value.deleted', 'a.js'], ['canvas:nope.key', 'b.js']]), prefixes: new Set() };
    expect(missingKeys({ en }, fakeUsed)).toEqual(['canvas:nope.key (used in b.js) is missing from en']);
    expect(unusedKeys({ en }, fakeUsed)).toEqual(['canvas:goal.count', 'canvas:goal.count']);
  });
});
