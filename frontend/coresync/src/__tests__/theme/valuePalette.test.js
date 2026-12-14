import { contrastRatio } from '../../styles/contrast';
import { VALUE_PALETTE } from '../../styles/palette';
import {
  MIN_ACCENT_CONTRAST, PALETTE_ACCENTS, THEME_SURFACES, accentFor, hexToOklch, oklchToHex, valueColorVars,
} from '../../theme/valuePalette';

/** Small deterministic PRNG so failures are reproducible. */
function mulberry32(seed) {
  let a = seed;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

describe('value accents per theme (I-09.17)', () => {
  test('every palette colour has a light and dark accent >= 3:1 on that theme\'s surface', () => {
    expect(Object.keys(PALETTE_ACCENTS).sort()).toEqual(VALUE_PALETTE.map((c) => c.hex.toUpperCase()).sort());
    for (const { light, dark } of Object.values(PALETTE_ACCENTS)) {
      expect(contrastRatio(light, THEME_SURFACES.light)).toBeGreaterThanOrEqual(MIN_ACCENT_CONTRAST);
      expect(contrastRatio(dark, THEME_SURFACES.dark)).toBeGreaterThanOrEqual(MIN_ACCENT_CONTRAST);
    }
  });

  test('palette lookups use the table (case-insensitive, #rgb ok)', () => {
    expect(accentFor('#f2a900', 'light')).toBe('#B7791F');
    expect(accentFor('#1565C0', 'dark')).toBe('#5AA9FF');
    expect(accentFor('#1565C0', 'light')).toBe('#1565C0');
  });

  test('OKLCH round-trips sRGB', () => {
    for (const hex of ['#1565C0', '#E5533D', '#FFD166', '#000000', '#FFFFFF', '#808080']) {
      expect(oklchToHex(hexToOklch(hex))).toBe(hex);
    }
  });

  test('palette accents reach 3:1 on every surface of their theme: page, surface and surface-2 (DS-06)', () => {
    const SURFACES = { light: ['#FFFFFF', '#F6F7F9', '#EDF0F4'], dark: ['#141C2B', '#1C2638', '#0B111C'] };
    for (const accents of Object.values(PALETTE_ACCENTS)) {
      for (const theme of ['light', 'dark']) {
        for (const bg of SURFACES[theme]) {
          expect(contrastRatio(accents[theme], bg)).toBeGreaterThanOrEqual(MIN_ACCENT_CONTRAST);
        }
      }
    }
  });

  test('property: 500 random colours reach >= 3:1 in both themes and keep a similar hue', () => {
    const random = mulberry32(42);
    for (let i = 0; i < 500; i += 1) {
      const hex = `#${Math.floor(random() * 0xFFFFFF).toString(16).padStart(6, '0').toUpperCase()}`;
      for (const theme of ['light', 'dark']) {
        const accent = accentFor(hex, theme);
        expect([hex, theme, contrastRatio(accent, THEME_SURFACES[theme]) >= MIN_ACCENT_CONTRAST]).toEqual([hex, theme, true]);
        const before = hexToOklch(hex);
        const after = hexToOklch(accent);
        if (before.c > 0.08 && after.c > 0.04 && accent !== hex) {
          const delta = Math.abs(Math.atan2(Math.sin(after.h - before.h), Math.cos(after.h - before.h)));
          expect(delta).toBeLessThan(0.6);       // radians: still recognisably the same colour
        }
      }
    }
  });

  test('colours that already pass are kept; extremes and garbage are handled', () => {
    expect(accentFor('#000080', 'light')).toBe('#000080');
    expect(contrastRatio(accentFor('#FFFFFF', 'light'), THEME_SURFACES.light)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(accentFor('#000000', 'dark'), THEME_SURFACES.dark)).toBeGreaterThanOrEqual(3);
    expect(accentFor('not-a-colour', 'dark')).toBe('#9AA5B6');
    expect(accentFor(undefined)).toBe('#6B7587');
  });

  test('valueColorVars exposes accent and stored fill as CSS variables', () => {
    expect(valueColorVars('#f2a900', 'light')).toEqual({ '--value-color': '#B7791F', '--value-fill': '#f2a900' });
    expect(valueColorVars(null, 'dark')['--value-fill']).toBe('transparent');
  });
});
