import { contrastRatio } from '../styles/contrast';
import { normalizeHex } from '../util/colorUtil';

/**
 * Value colours in both themes (I-09.17, plans/09 §9.7.3; DS-06: accents >= 3:1 on surface, page and surface-2).
 * The 12 stored swatch colours are unchanged on purpose, so existing values keep their colour.
 *
 * The user picks one colour, stored once. Stripes, dots, borders, icons and chart series use its per-theme
 * *accent*, which reaches >= 3:1 against the theme surface. Fills with text on them keep the stored colour
 * and pick the text colour with the higher contrast (colorUtil.getContrastColor).
 */
export const THEME_SURFACES = { light: '#FFFFFF', dark: '#141C2B' };   // --cs-surface per theme
export const MIN_ACCENT_CONTRAST = 3;

/** Palette colour → accent per theme (§9.7.3). Keys are upper-case hex. */
export const PALETTE_ACCENTS = {
  '#E5533D': { light: '#E5533D', dark: '#FF7A66' },   // Coral
  '#F2A900': { light: '#B7791F', dark: '#F2A900' },   // Amber
  '#FFD166': { light: '#A07A00', dark: '#FFD166' },   // Sun
  '#8BC34A': { light: '#5A8F29', dark: '#8BC34A' },   // Lime
  '#1F9D6B': { light: '#1A8C5F', dark: '#34C38F' },   // Emerald
  '#0E9AA7': { light: '#0B8A96', dark: '#22C3D0' },   // Teal
  '#38A3FF': { light: '#1F7FD6', dark: '#38A3FF' },   // Sky
  '#1565C0': { light: '#1565C0', dark: '#5AA9FF' },   // Azure
  '#4F46E5': { light: '#4F46E5', dark: '#8B85FF' },   // Indigo
  '#8E44AD': { light: '#8E44AD', dark: '#C084FC' },   // Violet
  '#C2185B': { light: '#C2185B', dark: '#F06292' },   // Raspberry
  '#64748B': { light: '#64748B', dark: '#94A3B8' },   // Slate
};

// --- sRGB ↔ OKLCH (Björn Ottosson's OKLab) -------------------------------------------------------------

const toLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const toGamma = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);

export function hexToOklch(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => toLinear(parseInt(hex.slice(i, i + 2), 16) / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s;
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  return { l: L, c: Math.hypot(A, B), h: Math.atan2(B, A) };
}

export function oklchToHex({ l: L, c, h }) {
  const A = c * Math.cos(h);
  const B = c * Math.sin(h);
  const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3;
  const m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3;
  const s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3;
  const rgb = [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
  return `#${rgb.map((v) => Math.round(Math.min(1, Math.max(0, toGamma(Math.min(1, Math.max(0, v))))) * 255)
    .toString(16).padStart(2, '0')).join('').toUpperCase()}`;
}

/**
 * Accent of a value colour for a theme. Palette colours use the table; custom colours keep hue and chroma and
 * step OKLCH lightness away from the surface (darker on light, lighter on dark) until the ratio is >= 3:1.
 */
export function accentFor(color, theme = 'light') {
  const hex = normalizeHex(color)?.toUpperCase();
  const mode = theme === 'dark' ? 'dark' : 'light';
  if (!hex) return mode === 'dark' ? '#9AA5B6' : '#6B7587';   // --cs-text-muted / --cs-border-strong tones
  if (PALETTE_ACCENTS[hex]) return PALETTE_ACCENTS[hex][mode];
  const surface = THEME_SURFACES[mode];
  if (contrastRatio(hex, surface) >= MIN_ACCENT_CONTRAST) return hex;
  const lch = hexToOklch(hex);
  const step = mode === 'dark' ? 0.02 : -0.02;
  let candidate = hex;
  for (let l = lch.l; l >= 0 && l <= 1; l += step) {
    // Reduce chroma a little as we go so out-of-gamut colours don't clip into a different hue.
    candidate = oklchToHex({ l, c: lch.c * Math.max(0.5, 1 - Math.abs(l - lch.l)), h: lch.h });
    if (contrastRatio(candidate, surface) >= MIN_ACCENT_CONTRAST) return candidate;
  }
  return mode === 'dark' ? '#FFFFFF' : '#000000';
}

/** Inline style that exposes a value's colours to CSS: `--value-color` (accent) and `--value-fill` (stored). */
export function valueColorVars(color, theme) {
  return { '--value-color': accentFor(color, theme), '--value-fill': normalizeHex(color) || 'transparent' };
}
