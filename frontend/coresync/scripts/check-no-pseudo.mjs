#!/usr/bin/env node
/** Post-build guard (I-01.18): the dev-only pseudo-locale must never reach a production bundle. */
import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

export function pseudoLeaks(dir) {
  const assets = join(dir, 'assets');
  return readdirSync(assets).filter((f) => f.endsWith('.js'))
    .filter((f) => /pseudoLocalize|Pseudo \(en-XA/.test(readFileSync(join(assets, f), 'utf8')));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const leaks = pseudoLeaks(resolve(process.argv[2] || 'build'));
  if (leaks.length) {
    console.error(`Pseudo-locale code found in the production build: ${leaks.join(', ')}`);
    process.exit(1);
  }
  console.log('no pseudo-locale in the build');
}
