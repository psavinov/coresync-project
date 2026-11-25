import { contrastRatio } from '../styles/contrast';

/** Expands #rgb to #rrggbb; returns null for anything that isn't a hex color. */
export function normalizeHex(color) {
  if (typeof color !== 'string') return null;
  const hex = color.trim().replace(/^#/, '');
  if (/^[0-9a-f]{3}$/i.test(hex)) return `#${hex.split('').map((c) => c + c).join('')}`;
  if (/^[0-9a-f]{6}$/i.test(hex)) return `#${hex}`;
  return null;
}

/** Text colours used on value colours (plans/09 §9.3). */
export const DARK_TEXT = '#111827';
export const LIGHT_TEXT = '#ffffff';

/**
 * The text colour (dark or white) with the **higher** WCAG contrast on the background
 * (#rgb or #rrggbb; FE-13, plans/11 I-09.02). The old luminance > 0.5 rule gave
 * mid-tones white text at ~3.4:1.
 */
export const getContrastColor = (background) => {
  const hex = normalizeHex(background) || '#ffffff';
  return contrastRatio(hex, DARK_TEXT) >= contrastRatio(hex, LIGHT_TEXT) ? DARK_TEXT : LIGHT_TEXT;
};

/** Best achievable ratio for text on this background (custom-colour warnings, I-09.03). */
export const bestTextContrast = (background) => {
  const hex = normalizeHex(background) || '#ffffff';
  return Math.max(contrastRatio(hex, DARK_TEXT), contrastRatio(hex, LIGHT_TEXT));
};

/** "rgb(r, g, b)" -> "#rrggbb"; unknown input -> "#000000" instead of throwing (FE-13). */
export function rgbToHex(rgb) {
  const parts = typeof rgb === 'string' ? rgb.match(/\d+/g) : null;
  if (!parts || parts.length < 3) return normalizeHex(rgb) || '#000000';
  return '#' + parts.slice(0, 3).map((x) => (+x).toString(16).padStart(2, '0')).join('');
}

export function iconMouseOverConstrastColor(event) {
  event.target.style.color = getContrastColor(rgbToHex(event.target.style.color));
}

export const contrastColorStyle = (data, property = 'color') => ({
  [property]: getContrastColor(data.color),
});
