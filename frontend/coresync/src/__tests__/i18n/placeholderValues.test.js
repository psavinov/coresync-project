/**
 * B-118: a `t('literal.key')` call with no options whose English string has {{placeholders}} shows the raw
 * placeholder ("{{name}} won't be told…"). Every such call must pass the values.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const SRC = resolve(__dirname, '../..');
const EN = join(SRC, 'locales/en');
const catalogue = Object.fromEntries(readdirSync(EN).map((f) => [f.replace('.json', ''), JSON.parse(readFileSync(join(EN, f), 'utf8'))]));
const lookup = (obj, key) => key.split('.').reduce((o, k) => (o && typeof o === 'object' ? o[k] : undefined), obj);
const sources = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
  if (e.isDirectory()) return ['__tests__', 'locales'].includes(e.name) ? [] : sources(join(dir, e.name));
  return /\.jsx?$/.test(e.name) ? [join(dir, e.name)] : [];
});

export function missingValues(code, file = 'file.js') {
  const ns = (code.match(/useTranslation\(\s*['"]([\w-]+)['"]/) || [])[1] || 'common';
  return [...code.matchAll(/\bt\(\s*'([\w.:-]+)'\s*\)/g)].flatMap((m) => {
    const [space, key] = m[1].includes(':') ? m[1].split(':') : [ns, m[1]];
    const text = lookup(catalogue[space], key) ?? lookup(catalogue[space], `${key}_other`);
    return typeof text === 'string' && /\{\{\s*\w+/.test(text) ? [`${file}: t('${m[1]}') → "${text}"`] : [];
  });
}

describe('i18n placeholders get their values (B-118)', () => {
  test('the check itself catches a call without values', () => {
    expect(missingValues("const { t } = useTranslation('common'); t('community.report.intro');")).toHaveLength(1);
    expect(missingValues("const { t } = useTranslation('common'); t('community.report.intro', { name });")).toHaveLength(0);
  });

  test('no call in the app leaves a {{placeholder}} unfilled', () => {
    const problems = sources(SRC).flatMap((file) => missingValues(readFileSync(file, 'utf8'), relative(SRC, file)));
    expect(problems).toEqual([]);
  });
});
