import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

// DS-24: `!important` is allowed only in the three global sheets (reduced motion, theme switching, utilities that
// must beat Bootstrap); this cap keeps the count from creeping up. Lower it when one goes; never raise it silently.
const CAP = { 'base.css': 11, 'vendor.css': 9, 'utilities.css': 1 };

test.each(Object.entries(CAP))('%s has at most %i !important', (file, cap) => {
  const css = readFileSync(resolve(__dirname, '../../styles', file), 'utf8');
  expect((css.match(/!important/g) || []).length).toBeLessThanOrEqual(cap);
});
