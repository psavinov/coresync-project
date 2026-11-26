#!/usr/bin/env node
/**
 * i18n checks (I-01.13). `npm run i18n:check` — fails on:
 *  - keys used in code (t('…'), tc('…'), i18n.t('ns:…'), <Trans i18nKey="…">) that are missing from `en`;
 *  - a locale whose key set differs from `en` (plural forms like _few/_many count as the same key);
 *  - a translation whose {{placeholders}} differ from the English text.
 * Unused `en` keys are listed as warnings (dynamic keys such as t(`theme.${x}`) keep their prefix alive).
 * The Vitest suite runs the same checks (src/__tests__/i18n/i18nTooling.test.js).
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

// Vitest serves modules under /@fs/…; strip that so the same paths work there and from the CLI.
const ROOT = resolve(decodeURIComponent(new URL('..', import.meta.url).pathname).replace(/^\/@fs/, ''));
const LOCALES = join(ROOT, 'src/locales');
const PLURAL = /_(zero|one|two|few|many|other)$/;
const DEFAULT_NS = 'common';

export function flatten(obj, prefix = '') {
  return Object.entries(obj).flatMap(([k, v]) => (v && typeof v === 'object' && !Array.isArray(v)
    ? flatten(v, `${prefix}${k}.`) : [[`${prefix}${k}`, v]]));
}

const placeholders = (text) => [...String(text).matchAll(/\{\{\s*([\w.]+)\s*\}\}/g)].map((m) => m[1]).sort();
const baseKey = (key) => key.replace(PLURAL, '');

export function loadCatalogues(dir = LOCALES) {
  const out = {};
  for (const lang of readdirSync(dir).filter((d) => statSync(join(dir, d)).isDirectory())) {
    for (const file of readdirSync(join(dir, lang)).filter((f) => f.endsWith('.json'))) {
      const ns = file.replace(/\.json$/, '');
      if (ns === 'quotes') continue;   // content lists, not keys (I-01.17)
      (out[lang] ||= {})[ns] = Object.fromEntries(flatten(JSON.parse(readFileSync(join(dir, lang, file), 'utf8'))));
    }
  }
  return out;
}

/** Locale parity against `en`: missing / extra keys and placeholder mismatches. */
export function parityProblems(catalogues) {
  const problems = [];
  const en = catalogues.en || {};
  for (const [lang, namespaces] of Object.entries(catalogues)) {
    if (lang === 'en') continue;
    for (const [ns, enKeys] of Object.entries(en)) {
      const keys = namespaces[ns];
      if (!keys) { problems.push(`${lang}/${ns}.json is missing`); continue; }
      const enBases = new Set(Object.keys(enKeys).map(baseKey));
      const bases = new Set(Object.keys(keys).map(baseKey));
      for (const k of enBases) if (!bases.has(k)) problems.push(`${lang}/${ns}: missing key ${k}`);
      for (const k of bases) if (!enBases.has(k)) problems.push(`${lang}/${ns}: extra key ${k}`);
      for (const [key, value] of Object.entries(keys)) {
        const enValue = enKeys[key] ?? enKeys[`${baseKey(key)}_other`] ?? enKeys[baseKey(key)];
        if (enValue === undefined) continue;
        const want = placeholders(enValue).filter((p) => p !== 'count' || !PLURAL.test(key));
        const got = placeholders(value).filter((p) => p !== 'count' || !PLURAL.test(key));
        if (want.join() !== got.join()) problems.push(`${lang}/${ns}: ${key} has {{${got.join(', ')}}} but en has {{${want.join(', ')}}}`);
      }
    }
  }
  return problems;
}

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return ['__tests__', 'test-utils', 'locales'].includes(name) ? [] : walk(path);
    return path.endsWith('.js') && !path.endsWith('setupTests.js') ? [path] : [];
  });
}

/** Keys referenced in source, as `ns:key`, plus dynamic prefixes (`ns:theme.`). */
export function usedKeys(srcDir = join(ROOT, 'src')) {
  const keys = new Map();   // "ns:key" → file
  const prefixes = new Set();
  for (const file of walk(srcDir)) {
    const code = readFileSync(file, 'utf8');
    const aliases = { t: DEFAULT_NS };
    for (const m of code.matchAll(/const \{ ([^}]*) \} = useTranslation\((?:'([\w-]+)')?\)/g)) {
      for (const part of m[1].split(',')) {
        const [name, alias] = part.split(':').map((s) => s.trim());
        if (name === 't') aliases[alias || 't'] = m[2] || DEFAULT_NS;
      }
    }
    const record = (fn, raw, dynamic) => {
      let ns = aliases[fn] || DEFAULT_NS;
      let key = raw;
      if (key.includes(':')) [ns, key] = key.split(':');
      if (dynamic) prefixes.add(`${ns}:${key}`);
      else keys.set(`${ns}:${key}`, relative(ROOT, file));
    };
    for (const m of code.matchAll(/\b(t|tc|tCanvas|tAuth)\(\s*'([\w.:-]+)'/g)) record(m[1], m[2], false);
    for (const m of code.matchAll(/\b(t|tc|tCanvas|tAuth)\(\s*`([\w.:-]*)\$\{/g)) record(m[1], m[2], true);
    for (const m of code.matchAll(/\bi18n\.t\(\s*'([\w-]+):([\w.-]+)'/g)) keys.set(`${m[1]}:${m[2]}`, relative(ROOT, file));
    for (const m of code.matchAll(/i18nKey="([\w.:-]+)"/g)) record('t', m[1], false);
    for (const m of code.matchAll(/labelKey: '([\w.-]+)'/g)) record('t', m[1], false);
  }
  return { keys, prefixes };
}

export function missingKeys(catalogues, used) {
  const en = catalogues.en || {};
  const has = (ns, key) => en[ns] && (key in en[ns] || `${key}_other` in en[ns] || `${key}_one` in en[ns]
    || Object.keys(en[ns]).some((k) => k.startsWith(`${key}.`)));
  // labelKey values are looked up by the component's own namespace; accept a match in any namespace.
  return [...used.keys].filter(([nsKey]) => {
    const [ns, key] = nsKey.split(':');
    return !has(ns, key) && !Object.keys(en).some((other) => has(other, key));
  }).map(([nsKey, file]) => `${nsKey} (used in ${file}) is missing from en`);
}

export function unusedKeys(catalogues, used) {
  const en = catalogues.en || {};
  const usedSet = new Set([...used.keys.keys()].map((k) => k.replace(PLURAL, '')));
  const out = [];
  for (const [ns, keys] of Object.entries(en)) {
    for (const key of Object.keys(keys)) {
      const id = `${ns}:${baseKey(key)}`;
      if (usedSet.has(id)) continue;
      if ([...usedSet].some((u) => id.startsWith(`${u}.`))) continue;          // t('x') where x is an object
      if ([...used.prefixes].some((p) => id.startsWith(p))) continue;
      if (ns === 'errors') continue;                                          // looked up by server code
      out.push(id);
    }
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const catalogues = loadCatalogues();
  const used = usedKeys();
  const errors = [...missingKeys(catalogues, used), ...parityProblems(catalogues)];
  const unused = [...new Set(unusedKeys(catalogues, used))];
  const langs = Object.keys(catalogues).join(', ');
  console.log(`i18n: ${used.keys.size} keys used in code; locales: ${langs}`);
  if (unused.length) console.warn(`Unused en keys (${unused.length}):\n  ${unused.join('\n  ')}`);
  if (errors.length) {
    console.error(`i18n check failed:\n  - ${errors.join('\n  - ')}`);
    process.exit(1);
  }
  console.log('i18n check passed');
}
