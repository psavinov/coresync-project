/**
 * Curated value colours (plans/09 §9.3). Each gets the text colour with the higher
 * WCAG contrast; all reach >= 4.5:1. The picker UI comes with I-09.03.
 */
export const VALUE_PALETTE = [
  { name: 'Coral', hex: '#E5533D' },
  { name: 'Amber', hex: '#F2A900' },
  { name: 'Sun', hex: '#FFD166' },
  { name: 'Lime', hex: '#8BC34A' },
  { name: 'Emerald', hex: '#1F9D6B' },
  { name: 'Teal', hex: '#0E9AA7' },
  { name: 'Sky', hex: '#38A3FF' },
  { name: 'Azure', hex: '#1565C0' },
  { name: 'Indigo', hex: '#4F46E5' },
  { name: 'Violet', hex: '#8E44AD' },
  { name: 'Raspberry', hex: '#C2185B' },
  { name: 'Slate', hex: '#64748B' },
];

/** Nearest palette colour (RGB distance) to a hex, for the "try this instead" suggestion. */
export function nearestPaletteColor(hex, palette = VALUE_PALETTE) {
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const target = rgb(hex);
  const distance = (c) => rgb(c.hex).reduce((sum, v, i) => sum + (v - target[i]) ** 2, 0);
  return palette.reduce((best, c) => (distance(c) < distance(best) ? c : best), palette[0]);
}
