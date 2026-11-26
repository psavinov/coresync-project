#!/usr/bin/env node
/**
 * Translator round-trip without git (I-01.14, plans/01 §1.3 "in-house" workflow).
 *
 *   npm run i18n:export -- --lang ru [--out ru.csv]   one CSV: namespace, key, en, translation, max_length
 *   npm run i18n:import -- --lang ru --in ru.csv       validates and writes src/locales/ru/<ns>.json
 *
 * CSV opens in Excel / Google Sheets / LibreOffice (UTF-8 with BOM). `max_length` is a hint: about 40 % over the
 * English text, tighter for `_short` keys. Import rejects rows whose {{placeholders}} differ from English and rows
 * for keys English doesn't have, reports them, and writes the rest. Empty translations are left out (they fall
 * back to English at runtime).
 */
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const ROOT = resolve(decodeURIComponent(new URL('..', import.meta.url).pathname).replace(/^\/@fs/, ''));
export const LOCALES = join(ROOT, 'src/locales');
const BOM = '﻿';
const COLUMNS = ['namespace', 'key', 'en', 'translation', 'max_length'];

const flatten = (obj, prefix = '') => Object.entries(obj).flatMap(([k, v]) => (v && typeof v === 'object' && !Array.isArray(v)
  ? flatten(v, `${prefix}${k}.`) : [[`${prefix}${k}`, v]]));
const placeholders = (text) => [...String(text).matchAll(/\{\{\s*([\w.]+)\s*\}\}|<(\d+)>/g)].map((m) => m[1] ?? `<${m[2]}>`).sort().join(',');

export function maxLength(key, en) {
  const factor = /_short$/.test(key) ? 1.3 : 1.4;
  return Math.max(4, Math.ceil(String(en).length * factor));
}

/** Nested object from dotted keys, in the order of `orderFrom` (the English file). */
function unflatten(entries, orderFrom) {
  const out = {};
  for (const [key] of flatten(orderFrom)) {
    if (!(key in entries)) continue;
    const parts = key.split('.');
    let node = out;
    parts.slice(0, -1).forEach((p) => { node = (node[p] ||= {}); });
    node[parts.at(-1)] = entries[key];
  }
  return out;
}

const csvCell = (value) => {
  const text = String(value ?? '');
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};

export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  const src = text.replace(/^﻿/, '');
  for (let i = 0; i < src.length; i += 1) {
    const ch = src[i];
    if (quoted) {
      if (ch === '"' && src[i + 1] === '"') { cell += '"'; i += 1; } else if (ch === '"') quoted = false; else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',') { row.push(cell); cell = ''; } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && src[i + 1] === '\n') i += 1;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.filter((r) => r.some((c) => c !== ''));
}

const namespaces = (dir) => readdirSync(join(dir, 'en')).filter((f) => f.endsWith('.json') && f !== 'quotes.json')
  .map((f) => f.replace(/\.json$/, '')).sort();
const readJson = (path) => (existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : {});

export function exportCsv(lang, dir = LOCALES) {
  const lines = [COLUMNS.join(',')];
  for (const ns of namespaces(dir)) {
    const current = Object.fromEntries(flatten(readJson(join(dir, lang, `${ns}.json`))));
    for (const [key, en] of flatten(readJson(join(dir, 'en', `${ns}.json`)))) {
      lines.push([ns, key, en, lang === 'en' ? en : current[key] ?? '', maxLength(key, en)].map(csvCell).join(','));
    }
  }
  return `${BOM}${lines.join('\n')}\n`;
}

/** Returns { written: [ns], rejected: [{line, reason}], count }. Writes only when `write` is true. */
export function importCsv(lang, csv, { dir = LOCALES, write = true } = {}) {
  const [header, ...rows] = parseCsv(csv);
  const col = Object.fromEntries(COLUMNS.map((name) => [name, header?.indexOf(name)]));
  if ([col.namespace, col.key, col.translation].some((i) => i === undefined || i < 0)) {
    throw new Error(`CSV needs the columns ${COLUMNS.join(', ')}`);
  }
  const byNs = {};
  const rejected = [];
  let count = 0;
  rows.forEach((row, index) => {
    const line = index + 2;
    const [ns, key, translation] = [row[col.namespace], row[col.key], row[col.translation] ?? ''];
    const en = Object.fromEntries(flatten(readJson(join(dir, 'en', `${ns}.json`))));
    if (!(key in en)) { rejected.push({ line, reason: `${ns}:${key} is not an English key` }); return; }
    if (!translation.trim()) return;
    if (placeholders(translation) !== placeholders(en[key])) {
      rejected.push({ line, reason: `${ns}:${key} placeholders {${placeholders(translation)}} ≠ English {${placeholders(en[key])}}` });
      return;
    }
    (byNs[ns] ||= {})[key] = translation;
    count += 1;
  });
  const written = [];
  for (const [ns, entries] of Object.entries(byNs)) {
    const enTree = readJson(join(dir, 'en', `${ns}.json`));
    const content = `${JSON.stringify(unflatten(entries, enTree), null, 2)}\n`;
    if (write) {
      mkdirSync(join(dir, lang), { recursive: true });
      writeFileSync(join(dir, lang, `${ns}.json`), content);
    }
    written.push(ns);
  }
  return { written: written.sort(), rejected, count };
}

const arg = (name) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > 0 ? process.argv[i + 1] : undefined;
};

if (import.meta.url === `file://${process.argv[1]}`) {
  const command = process.argv[2];
  const lang = arg('lang');
  if (!lang || !['export', 'import'].includes(command)) {
    console.error('usage: i18n-transfer.mjs export|import --lang <ru|es> [--out file.csv | --in file.csv]');
    process.exit(2);
  }
  if (command === 'export') {
    const out = arg('out') || `i18n-${lang}.csv`;
    writeFileSync(out, exportCsv(lang));
    console.log(`wrote ${out}`);
  } else {
    const file = arg('in') || `i18n-${lang}.csv`;
    const result = importCsv(lang, readFileSync(file, 'utf8'));
    console.log(`imported ${result.count} strings into ${lang}: ${result.written.join(', ') || 'nothing'}`);
    if (result.rejected.length) {
      console.error(`rejected ${result.rejected.length} rows:\n  ${result.rejected.map((r) => `line ${r.line}: ${r.reason}`).join('\n  ')}`);
      process.exit(1);
    }
  }
}
