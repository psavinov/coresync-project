import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  PAIRS, checkPairs, contrastRatio, parseTokens,
} from '../../styles/contrast';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');
const TOKENS = parseTokens(read('src/styles/tokens.css'));
const APP_CSS = ['src/styles/legacy/style.css', 'src/styles/legacy/index.css'];

describe('design tokens (I-09.01)', () => {
  test('contrast maths matches WCAG reference values', () => {
    expect(contrastRatio('#FFFFFF', '#000000')).toBeCloseTo(21, 5);
    expect(contrastRatio('#1565C0', '#FFFFFF')).toBeCloseTo(5.75, 1);
    expect(contrastRatio('#fff', '#2dc997')).toBeLessThan(2.2);     // why the template green had to go
  });

  test('every text token pair is >= 4.5:1 and UI boundaries >= 3:1', () => {
    const failures = checkPairs(TOKENS).filter((r) => !r.ok);
    expect(failures).toEqual([]);
    expect(PAIRS.every((p) => p.fg in TOKENS && p.bg in TOKENS)).toBe(true);
  });

  test('a missing or weak token fails the check', () => {
    const [result] = checkPairs({ 'cs-text': '#999999', 'cs-surface': '#FFFFFF' }, [
      { fg: 'cs-text', bg: 'cs-surface', min: 4.5 }]);
    expect(result.ok).toBe(false);
    expect(checkPairs({}, [{ fg: 'cs-x', bg: 'cs-y', min: 3 }])[0].ok).toBe(false);
  });

  test.each(APP_CSS)('no template green or raw colours left in %s', (file) => {
    const css = read(file).replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).not.toMatch(/#2dc997|#2dca98|#18d26e|#49d6a9|#51d8ad|#a4ebd4/i);
    expect(css.match(/#[0-9a-f]{3,8}\b|rgba?\(/gi)).toBeNull();
  });

  test('the template green is gone from the source too', () => {
    expect(read('index.html')).not.toMatch(/#2dc997/i);
  });
});
