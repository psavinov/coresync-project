/**
 * Pseudo-locale `en-XA` (I-01.18, dev only): "[Ŝàvé ~~]" shows untranslated text (no brackets), truncation (the
 * closing bracket is cut off) and layout that can't take +40 % length. {{placeholders}}, <0>…</0> tags and
 * plural suffixes stay intact so interpolation still works.
 */
const ACCENTS = {
  a: 'à', b: 'ƀ', c: 'ç', d: 'ď', e: 'é', f: 'ƒ', g: 'ĝ', h: 'ĥ', i: 'í', j: 'ĵ', k: 'ķ', l: 'ľ', m: 'ɱ', n: 'ñ', o: 'ö',
  p: 'þ', q: 'ǫ', r: 'ŕ', s: 'š', t: 'ţ', u: 'ü', v: 'ṽ', w: 'ŵ', x: 'ẋ', y: 'ý', z: 'ž',
  A: 'À', B: 'Ɓ', C: 'Ç', D: 'Ď', E: 'É', F: 'Ƒ', G: 'Ĝ', H: 'Ĥ', I: 'Í', J: 'Ĵ', K: 'Ķ', L: 'Ľ', M: 'Ṁ', N: 'Ñ', O: 'Ö',
  P: 'Þ', Q: 'Ǫ', R: 'Ŕ', S: 'Ŝ', T: 'Ţ', U: 'Ü', V: 'Ṽ', W: 'Ŵ', X: 'Ẋ', Y: 'Ý', Z: 'Ž',
};
const PROTECTED = /(\{\{[^}]+\}\}|<\/?\d+>|<\/?[a-z]+\s*\/?>)/;

export const PSEUDO_LANGUAGE = 'en-XA';

export function pseudoLocalize(text) {
  if (typeof text !== 'string' || !text) return text;
  const body = text.split(PROTECTED).map((part, i) => (i % 2 ? part : part.replace(/[A-Za-z]/g, (ch) => ACCENTS[ch] || ch))).join('');
  const visible = text.replace(new RegExp(PROTECTED.source, 'g'), '').length;
  // +40 % as word-sized chunks: real translations get longer by more words, not by one unbreakable run.
  const pad = '~'.repeat(Math.max(1, Math.round(visible * 0.4))).match(/~{1,8}/g).join(' ');
  return `[${body} ${pad}]`;
}

export function pseudoBundle(bundle) {
  if (typeof bundle === 'string') return pseudoLocalize(bundle);
  if (Array.isArray(bundle)) return bundle.map(pseudoBundle);
  if (bundle && typeof bundle === 'object') return Object.fromEntries(Object.entries(bundle).map(([k, v]) => [k, pseudoBundle(v)]));
  return bundle;
}
