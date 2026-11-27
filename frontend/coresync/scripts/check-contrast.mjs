#!/usr/bin/env node
// Contrast check for design tokens (plans/11 I-09.01): `npm run check:contrast`.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { checkPairs, parseThemes, scrimWorstCase } from '../src/styles/contrast.js';

const file = fileURLToPath(new URL('../src/styles/tokens.css', import.meta.url));
const themes = parseThemes(readFileSync(file, 'utf8'));
const results = Object.entries(themes).flatMap(([theme, tokens]) => checkPairs(tokens).map((r) => ({ ...r, theme })));
for (const r of results) {
  console.log(`${r.ok ? 'ok  ' : 'FAIL'} ${r.theme.padEnd(5)} ${r.ratio.toFixed(2).padStart(5)} >= ${r.min}  --${r.fg} on --${r.bg}`);
}
// I-04.20: white text over the photo scrim, composited on a pure white part of the image.
const css = readFileSync(file, 'utf8');
const darkAt = css.indexOf('[data-bs-theme="dark"] {');
for (const [theme, part] of [['light', css.slice(0, darkAt)], ['dark', css.slice(darkAt)]]) {
  const scrim = part.match(/--cs-overlay:\s*(rgba\([^)]*\))/)[1];
  const ratio = scrimWorstCase(scrim);
  results.push({ ok: ratio >= 4.5, ratio, min: 4.5, fg: 'cs-white', bg: `cs-overlay over white`, theme });
  console.log(`${ratio >= 4.5 ? 'ok  ' : 'FAIL'} ${theme.padEnd(5)} ${ratio.toFixed(2).padStart(5)} >= 4.5  --cs-white on --cs-overlay over a white photo`);
}
const failed = results.filter((r) => !r.ok);
if (failed.length) {
  console.error(`\n${failed.length} token pair(s) below the required contrast.`);
  process.exit(1);
}
console.log(`\nAll ${results.length} token pairs pass.`);
