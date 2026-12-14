import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseThemes, contrastRatio } from '../../styles/contrast';

// Chart series (DS-06): every series stays apart from every other for common colour-vision deficiencies.
// Machado et al. (2009) full-severity matrices on linear RGB, distance in OKLab.
const CVD = {
  deuteranopia: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
  protanopia: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  tritanopia: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
};
const toLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const clamp = (v) => Math.min(1, Math.max(0, v));
function oklab([r, g, b]) {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
function seen(hex, matrix) {
  const rgb = [1, 3, 5].map((i) => toLinear(parseInt(hex.slice(i, i + 2), 16) / 255));
  return oklab(matrix ? matrix.map((row) => clamp(row.reduce((sum, k, j) => sum + k * rgb[j], 0))) : rgb);
}
const distance = (a, b) => Math.min(...[null, ...Object.values(CVD)].map((m) => Math.hypot(...seen(a, m).map((v, i) => v - seen(b, m)[i]))));

const themes = parseThemes(readFileSync(resolve(__dirname, '../../styles/tokens.css'), 'utf8'));
const SURFACES = { light: ['cs-surface', 'cs-bg', 'cs-surface-2'], dark: ['cs-surface', 'cs-bg', 'cs-surface-2'] };

describe.each(['light', 'dark'])('chart series in %s (DS-06)', (theme) => {
  const series = [1, 2, 3, 4, 5, 6, 7, 8].map((n) => themes[theme][`cs-chart-${n}`]);

  test('each series is >= 3:1 on page, surface and surface-2', () => {
    for (const hex of series) {
      for (const bg of SURFACES[theme]) expect(contrastRatio(hex, themes[theme][bg])).toBeGreaterThanOrEqual(3);
    }
  });

  test('no two series collapse under deuteranopia, protanopia or tritanopia (OKLab ΔE >= 0.025)', () => {
    const close = [];
    series.forEach((a, i) => series.slice(i + 1).forEach((b, j) => {
      if (distance(a, b) < 0.025) close.push(`${i + 1}–${i + j + 2}`);
    }));
    expect(close).toEqual([]);
  });
});
