import { DARK_TEXT, LIGHT_TEXT, bestTextContrast, getContrastColor } from '../../util/colorUtil';
import { contrastRatio } from '../../styles/contrast';
import { VALUE_PALETTE } from '../../styles/palette';

// Expected text colour per swatch (plans/09 §9.3 table).
const EXPECTED = {
  Coral: DARK_TEXT, Amber: DARK_TEXT, Sun: DARK_TEXT, Lime: DARK_TEXT, Emerald: DARK_TEXT, Teal: DARK_TEXT,
  Sky: DARK_TEXT, Azure: LIGHT_TEXT, Indigo: LIGHT_TEXT, Violet: LIGHT_TEXT, Raspberry: LIGHT_TEXT, Slate: LIGHT_TEXT,
};

describe('getContrastColor picks the higher ratio (I-09.02)', () => {
  test('palette has 12 distinct swatches', () => {
    expect(VALUE_PALETTE).toHaveLength(12);
    expect(new Set(VALUE_PALETTE.map((c) => c.hex.toLowerCase())).size).toBe(12);
  });

  test.each(VALUE_PALETTE)('$name ($hex) gets readable text', ({ name, hex }) => {
    const text = getContrastColor(hex);
    expect(text).toBe(EXPECTED[name]);
    expect(contrastRatio(hex, text)).toBeGreaterThanOrEqual(4.5);
    expect(bestTextContrast(hex)).toBeCloseTo(contrastRatio(hex, text), 5);
  });

  test('mid-tones no longer get low-contrast white text', () => {
    // #E5533D got white at ~3.6:1 with the old luminance > 0.5 rule
    expect(contrastRatio('#E5533D', LIGHT_TEXT)).toBeLessThan(4.5);
    expect(getContrastColor('#E5533D')).toBe(DARK_TEXT);
  });

  test('custom colours where neither text reaches 4.5:1 are detectable', () => {
    expect(bestTextContrast('#7a7a7a')).toBeLessThan(4.5);
  });
});
