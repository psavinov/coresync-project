#!/usr/bin/env node
// CSS, font and initial-JS budget for the built app (I-09.24, plans/09 §9.6; I-04.26 initial JS). Runs after every `npm run build`
// (postbuild), so the build fails when a budget is exceeded. Usage: node scripts/check-budget.mjs [buildDir]
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { gzipSync } from 'node:zlib';

export const BUDGET = {
  cssGzip: 37 * 1024,     // all app CSS, gzip (35 → 37 KB on 2026-12-15: B-107…B-112 used the last of the headroom)
  fontsPerPage: 120 * 1024, // woff2 a page needs for en/es/ru: Latin (incl. á é ñ ¿) + Cyrillic + Cyrillic-Ext
  initialJsGzip: 250 * 1024, // I-04.26: the entry script and everything it imports statically (lazy chunks excluded)
  vendorCssGzip: 3 * 1024,  // I-13.02: third-party widget CSS loaded lazily with its widget (ALTCHA on the bot-checked forms)
};
// Lazily loaded vendor widget stylesheets, kept out of the app CSS budget (I-13.02: ALTCHA's styles used to be injected
// by its JS; the CSP-friendly build ships them as a file instead).
const VENDOR_CSS = /^altchaWidget-.*\.css$/;
const PAGE_FONT_SUBSETS = ['latin', 'cyrillic', 'cyrillic-ext'];

/** Gzip size of the JS the first page needs: index.html's module scripts and modulepreloads, plus their static
 * imports, followed recursively. Dynamic `import()` chunks (routes, zxcvbn dictionaries…) don't count. */
export function initialJs(dir) {
  if (!existsSync(join(dir, 'index.html'))) return { files: [], gzip: 0 };
  const html = readFileSync(join(dir, 'index.html'), 'utf8');
  const roots = [...html.matchAll(/<(?:script[^>]*type="module"[^>]*src|link[^>]*rel="modulepreload"[^>]*href)="\/?([^"]+\.js)"/g)].map((m) => m[1]);
  const seen = new Set();
  const queue = [...roots];
  while (queue.length) {
    const file = queue.pop();
    if (seen.has(file)) continue;
    seen.add(file);
    const code = readFileSync(join(dir, file), 'utf8');
    const base = file.slice(0, file.lastIndexOf('/') + 1);
    // static forms only: import{a}from"./x.js" · import"./x.js" · export{a}from"./x.js" (never import("./x.js"))
    for (const m of code.matchAll(/(?:^|[;\n}])\s*(?:import|export)\s*(?:[^"'();]*?from\s*)?["']\.\/([^"']+\.js)["']/g)) {
      queue.push(base + m[1]);
    }
  }
  const files = [...seen];
  return { files, gzip: files.reduce((sum, f) => sum + gzipSync(readFileSync(join(dir, f)), { level: 9 }).length, 0) };
}

export function measure(dir) {
  const assets = join(dir, 'assets');
  const files = readdirSync(assets);
  const size = (name) => readFileSync(join(assets, name)).length;
  const css = files.filter((f) => f.endsWith('.css') && !VENDOR_CSS.test(f));
  const vendorCss = files.filter((f) => VENDOR_CSS.test(f));
  const gz = (list) => list.reduce((sum, f) => sum + gzipSync(readFileSync(join(assets, f)), { level: 9 }).length, 0);
  const fonts = files.filter((f) => /\.(woff2?|ttf|otf|eot)$/.test(f));
  const subset = (f) => (f.match(/^inter-([a-z-]+?)-wght-normal/) || [])[1];
  return {
    cssGzip: gz(css),
    vendorCssGzip: gz(vendorCss),
    fontsPerPage: fonts.filter((f) => PAGE_FONT_SUBSETS.includes(subset(f))).reduce((sum, f) => sum + size(f), 0),
    fontsTotal: fonts.reduce((sum, f) => sum + size(f), 0),
    foreignFonts: fonts.filter((f) => !f.startsWith('inter-') || !f.endsWith('.woff2')),
    initialJsGzip: initialJs(dir).gzip,
  };
}

export function check(result, budget = BUDGET) {
  const problems = [];
  if (result.cssGzip > budget.cssGzip) problems.push(`CSS ${kb(result.cssGzip)} gzip > ${kb(budget.cssGzip)}`);
  if (result.vendorCssGzip > budget.vendorCssGzip) problems.push(`vendor widget CSS ${kb(result.vendorCssGzip)} gzip > ${kb(budget.vendorCssGzip)}`);
  if (result.fontsPerPage > budget.fontsPerPage) problems.push(`fonts per page ${kb(result.fontsPerPage)} > ${kb(budget.fontsPerPage)}`);
  if (result.initialJsGzip > budget.initialJsGzip) problems.push(`initial JS ${kb(result.initialJsGzip)} gzip > ${kb(budget.initialJsGzip)}`);
  if (result.foreignFonts.length) problems.push(`unexpected font files (icon font?): ${result.foreignFonts.join(', ')}`);
  return problems;
}

const kb = (bytes) => `${(bytes / 1024).toFixed(1)} KB`;

/** Free room under each budget (DS-03), e.g. "headroom: CSS 4.1 KB · fonts 29.2 KB · initial JS 65.6 KB"; negative when over. */
export function headroom(result, budget = BUDGET) {
  const free = (used, limit) => kb(limit - used);
  return `headroom: CSS ${free(result.cssGzip, budget.cssGzip)} · fonts ${free(result.fontsPerPage, budget.fontsPerPage)} · `
    + `initial JS ${free(result.initialJsGzip, budget.initialJsGzip)}`;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const result = measure(resolve(process.argv[2] || 'build'));
  console.log(`CSS ${kb(result.cssGzip)} gzip (budget ${kb(BUDGET.cssGzip)}; vendor widgets ${kb(result.vendorCssGzip)}) · fonts per page ${kb(result.fontsPerPage)} `
    + `(budget ${kb(BUDGET.fontsPerPage)}; ${kb(result.fontsTotal)} shipped in total) · initial JS ${kb(result.initialJsGzip)} gzip `
    + `(budget ${kb(BUDGET.initialJsGzip)})`);
  console.log(headroom(result));
  const problems = check(result);
  if (problems.length) {
    console.error(`Budget exceeded:\n  - ${problems.join('\n  - ')}`);
    process.exit(1);
  }
}
