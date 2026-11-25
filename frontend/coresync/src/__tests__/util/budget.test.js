import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { randomBytes } from 'node:crypto';
import { BUDGET, check, measure } from '../../../scripts/check-budget.mjs';

let dir;
const asset = (name, content) => writeFileSync(join(dir, 'assets', name), content);

beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), 'cs-budget-'));
  mkdirSync(join(dir, 'assets'));
});
afterEach(() => rmSync(dir, { recursive: true, force: true }));

describe('CSS / font budget gate (I-09.24)', () => {
  test('a build within budget passes', () => {
    asset('index-a.css', '.a{color:var(--cs-text)}'.repeat(100));
    asset('inter-latin-wght-normal-x.woff2', Buffer.alloc(48 * 1024));
    asset('inter-cyrillic-wght-normal-x.woff2', Buffer.alloc(19 * 1024));
    asset('inter-latin-ext-wght-normal-x.woff2', Buffer.alloc(85 * 1024));     // only fetched for rare glyphs
    const result = measure(dir);
    expect(result.fontsPerPage).toBe(67 * 1024);
    expect(check(result)).toEqual([]);
  });

  test('fails when CSS gzip is over 35 KB', () => {
    asset('index-a.css', randomBytes(40 * 1024).toString('hex'));              // incompressible enough
    expect(check(measure(dir)).join()).toMatch(/CSS .* gzip > 35.0 KB/);
  });

  test('fails when page fonts exceed 120 KB or an icon font sneaks in', () => {
    asset('inter-latin-wght-normal-x.woff2', Buffer.alloc(BUDGET.fontsPerPage));
    asset('inter-cyrillic-wght-normal-x.woff2', Buffer.alloc(1024));
    asset('bootstrap-icons.woff2', Buffer.alloc(10));
    const problems = check(measure(dir)).join('\n');
    expect(problems).toMatch(/fonts per page/);
    expect(problems).toMatch(/unexpected font files .*bootstrap-icons\.woff2/);
  });
});
