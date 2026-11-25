#!/usr/bin/env node
// CSS and font budget for the built app (I-09.24, plans/09 §9.6). Runs after every `npm run build`
// (postbuild), so the build fails when a budget is exceeded. Usage: node scripts/check-budget.mjs [buildDir]
import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { gzipSync } from 'node:zlib';

export const BUDGET = {
  cssGzip: 35 * 1024,     // all app CSS, gzip
  fontsPerPage: 120 * 1024, // woff2 a page needs for en/es/ru: Latin (incl. á é ñ ¿) + Cyrillic + Cyrillic-Ext
};
const PAGE_FONT_SUBSETS = ['latin', 'cyrillic', 'cyrillic-ext'];

export function measure(dir) {
  const assets = join(dir, 'assets');
  const files = readdirSync(assets);
  const size = (name) => readFileSync(join(assets, name)).length;
  const css = files.filter((f) => f.endsWith('.css'));
  const fonts = files.filter((f) => /\.(woff2?|ttf|otf|eot)$/.test(f));
  const subset = (f) => (f.match(/^inter-([a-z-]+?)-wght-normal/) || [])[1];
  return {
    cssGzip: css.reduce((sum, f) => sum + gzipSync(readFileSync(join(assets, f)), { level: 9 }).length, 0),
    fontsPerPage: fonts.filter((f) => PAGE_FONT_SUBSETS.includes(subset(f))).reduce((sum, f) => sum + size(f), 0),
    fontsTotal: fonts.reduce((sum, f) => sum + size(f), 0),
    foreignFonts: fonts.filter((f) => !f.startsWith('inter-') || !f.endsWith('.woff2')),
  };
}

export function check(result, budget = BUDGET) {
  const problems = [];
  if (result.cssGzip > budget.cssGzip) problems.push(`CSS ${kb(result.cssGzip)} gzip > ${kb(budget.cssGzip)}`);
  if (result.fontsPerPage > budget.fontsPerPage) problems.push(`fonts per page ${kb(result.fontsPerPage)} > ${kb(budget.fontsPerPage)}`);
  if (result.foreignFonts.length) problems.push(`unexpected font files (icon font?): ${result.foreignFonts.join(', ')}`);
  return problems;
}

const kb = (bytes) => `${(bytes / 1024).toFixed(1)} KB`;

if (import.meta.url === `file://${process.argv[1]}`) {
  const result = measure(resolve(process.argv[2] || 'build'));
  console.log(`CSS ${kb(result.cssGzip)} gzip (budget ${kb(BUDGET.cssGzip)}) · fonts per page ${kb(result.fontsPerPage)} `
    + `(budget ${kb(BUDGET.fontsPerPage)}; ${kb(result.fontsTotal)} shipped in total)`);
  const problems = check(result);
  if (problems.length) {
    console.error(`Budget exceeded:\n  - ${problems.join('\n  - ')}`);
    process.exit(1);
  }
}
