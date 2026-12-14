// DS-22: the checkable part of the voice and glossary (docs/design-system.md) for the English copy.
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const DIR = resolve(__dirname, '../../locales/en');
const strings = readdirSync(DIR).filter((f) => f.endsWith('.json')).flatMap((file) => {
  const out = [];
  const walk = (node, path) => {
    if (typeof node === 'string') out.push([`${file}:${path}`, node]);
    else if (node && typeof node === 'object') Object.entries(node).forEach(([k, v]) => walk(v, path ? `${path}.${k}` : k));
  };
  walk(JSON.parse(readFileSync(resolve(DIR, file), 'utf8')), '');
  return out;
});

describe('voice and glossary (en)', () => {
  test('no generic button labels: OK, Submit, Yes, No', () => {
    expect(strings.filter(([, s]) => /^(ok|submit|yes|no)$/i.test(s.trim()))).toEqual([]);
  });

  test('glossary nouns: action (not habit / task), log in (not sign in), no "missed"', () => {
    const offGlossary = /\b(habits?|tasks?|to-dos?|sign[ -]?in|signed in|missed)\b/i;
    const allowed = /Loop Habit Tracker|actions \(habits\)/;   // naming another app; explaining our word for theirs
    expect(strings.filter(([, s]) => offGlossary.test(s.replace(new RegExp(allowed, 'g'), '')))).toEqual([]);
  });

  test('errors say what to do, not just a code', () => {
    const errors = strings.filter(([key]) => key.startsWith('errors.json:') && /^[A-Z_]+$|^http$/.test(key.split(':')[1]));
    expect(errors.filter(([, s]) => /^\(?HTTP \d|^[A-Z_]+$/.test(s.trim()))).toEqual([]);
  });
});
