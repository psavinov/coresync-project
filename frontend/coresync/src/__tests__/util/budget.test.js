import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { randomBytes } from 'node:crypto';
import { BUDGET, check, headroom, initialJs, measure } from '../../../scripts/check-budget.mjs';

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

  test('reports the free room under each budget (DS-03)', () => {
    const line = headroom({ cssGzip: 32 * 1024, fontsPerPage: 100 * 1024, initialJsGzip: 260 * 1024 });
    expect(line).toBe('headroom: CSS 5.0 KB · fonts 20.0 KB · initial JS -10.0 KB');
  });

  test('fails when CSS gzip is over 37 KB', () => {
    asset('index-a.css', randomBytes(40 * 1024).toString('hex'));              // incompressible enough
    expect(check(measure(dir)).join()).toMatch(/CSS .* gzip > 37.0 KB/);
  });

  test('lazy vendor widget CSS has its own 3 KB budget, outside the app CSS (I-13.02)', () => {
    asset('index-a.css', randomBytes(17 * 1024).toString('hex').slice(0, 30 * 1024));
    asset('altchaWidget-x.css', randomBytes(2 * 1024).toString('hex'));
    const result = measure(dir);
    expect(result.vendorCssGzip).toBeGreaterThan(2 * 1024);
    expect(result.cssGzip).toBeLessThan(BUDGET.cssGzip);
    expect(check(result)).toEqual([]);
    asset('altchaWidget-x.css', randomBytes(4 * 1024).toString('hex'));
    expect(check(measure(dir)).join()).toMatch(/vendor widget CSS .* gzip > 3.0 KB/);
  });

  test('fails when page fonts exceed 120 KB or an icon font sneaks in', () => {
    asset('inter-latin-wght-normal-x.woff2', Buffer.alloc(BUDGET.fontsPerPage));
    asset('inter-cyrillic-wght-normal-x.woff2', Buffer.alloc(1024));
    asset('bootstrap-icons.woff2', Buffer.alloc(10));
    const problems = check(measure(dir)).join('\n');
    expect(problems).toMatch(/fonts per page/);
    expect(problems).toMatch(/unexpected font files .*bootstrap-icons\.woff2/);
  });

  test('initial JS counts the entry and its static imports, not lazy chunks (I-04.26)', () => {
    writeFileSync(join(dir, 'index.html'), '<script type="module" crossorigin src="/assets/index-a.js"></script>'
      + '<link rel="modulepreload" href="/assets/vendor-b.js">');
    asset('index-a.js', 'import{x}from"./shared-c.js";import"./side-d.js";const r=()=>import("./route-e.js");');
    asset('vendor-b.js', 'export const v=1;');
    asset('shared-c.js', 'export{y}from"./deep-f.js";');
    asset('side-d.js', 'console.log(1)');
    asset('deep-f.js', 'export const y=2;');
    asset('route-e.js', randomBytes(300 * 1024).toString('hex'));              // lazy: never counted
    expect(initialJs(dir).files.sort()).toEqual(['assets/deep-f.js', 'assets/index-a.js', 'assets/shared-c.js',
      'assets/side-d.js', 'assets/vendor-b.js']);
    expect(check(measure(dir))).toEqual([]);
    asset('side-d.js', randomBytes(260 * 1024).toString('hex'));
    expect(check(measure(dir)).join()).toMatch(/initial JS .* gzip > 250.0 KB/);
  });
});
