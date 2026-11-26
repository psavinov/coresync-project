import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { exportCsv, importCsv, LOCALES, maxLength, parseCsv } from '../../../scripts/i18n-transfer.mjs';

let dir;
beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), 'i18n-'));
  cpSync(join(LOCALES, 'en'), join(dir, 'en'), { recursive: true });
});
afterEach(() => rmSync(dir, { recursive: true, force: true }));

const row = (ns, key, translation) => `${ns},${key},,${translation},`;

describe('i18n export / import (I-01.14)', () => {
  test('round trip: export → import gives back identical catalogues', () => {
    const csv = exportCsv('en', dir);
    const result = importCsv('xx', csv, { dir });
    expect(result.rejected).toEqual([]);
    for (const file of readdirSync(join(dir, 'en')).filter((f) => f !== 'quotes.json')) {
      expect(JSON.parse(readFileSync(join(dir, 'xx', file), 'utf8'))).toEqual(JSON.parse(readFileSync(join(dir, 'en', file), 'utf8')));
    }
  });

  test('the CSV has a header, a BOM for spreadsheets and a length hint', () => {
    const csv = exportCsv('ru', dir);
    expect(csv.startsWith('﻿namespace,key,en,translation,max_length\n')).toBe(true);
    expect(csv).toContain('canvas,toolbar.add_value,Add value,,13');
    expect(maxLength('target.min_short', 'Min')).toBe(4);
    expect(maxLength('x', 'Twenty characters!!!')).toBe(28);
  });

  test('rows with mismatched placeholders or unknown keys are rejected and reported; the rest is written', () => {
    const csv = ['namespace,key,en,translation,max_length',
      row('canvas', 'value.deleted', '"Удалено \'{{name}}\'."'),
      row('canvas', 'toolbar.add_value', 'Добавить ценность'),
      row('canvas', 'no.such.key', 'x'),
      row('canvas', 'goal.card.target_add', ''),
      row('canvas', 'value.editor.low_contrast', '"Плохо читается. Попробуйте {{suggestion}}."'),
    ].join('\n');
    const result = importCsv('ru', csv, { dir });
    expect(result.count).toBe(1);
    expect(result.rejected.map((r) => r.line)).toEqual([2, 4, 6]);
    expect(result.rejected[0].reason).toMatch(/placeholders \{name\} ≠ English \{title\}/);
    expect(result.rejected[2].reason).toMatch(/<0>/);   // <Trans> component tags count as placeholders
    const ru = JSON.parse(readFileSync(join(dir, 'ru', 'canvas.json'), 'utf8'));
    expect(ru).toEqual({ toolbar: { add_value: 'Добавить ценность' } });
  });

  test('CSV parsing handles quotes, commas, newlines and CRLF', () => {
    expect(parseCsv('﻿a,b\r\n"x, ""y""","line1\nline2"\r\n')).toEqual([['a', 'b'], ['x, "y"', 'line1\nline2']]);
    expect(() => importCsv('ru', 'foo,bar\n1,2', { dir })).toThrow(/needs the columns/);
  });
});
