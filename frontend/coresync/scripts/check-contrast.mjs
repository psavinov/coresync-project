#!/usr/bin/env node
// Contrast check for design tokens (plans/11 I-09.01): `npm run check:contrast`.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { checkPairs, parseTokens } from '../src/styles/contrast.js';

const file = fileURLToPath(new URL('../src/styles/tokens.css', import.meta.url));
const results = checkPairs(parseTokens(readFileSync(file, 'utf8')));
for (const r of results) {
  console.log(`${r.ok ? 'ok  ' : 'FAIL'} ${r.ratio.toFixed(2).padStart(5)} >= ${r.min}  --${r.fg} on --${r.bg}`);
}
const failed = results.filter((r) => !r.ok);
if (failed.length) {
  console.error(`\n${failed.length} token pair(s) below the required contrast.`);
  process.exit(1);
}
console.log(`\nAll ${results.length} token pairs pass.`);
