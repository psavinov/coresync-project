/**
 * WCAG 2.x contrast for design tokens (plans/11 I-09.01). Used by
 * `npm run check:contrast` and by a unit test, so a token change that breaks
 * contrast fails the build.
 */

/** `--cs-name: #hex;` declarations from a CSS text (only hex values; others are ignored). */
export function parseTokens(css) {
  return parseHexTokens(css.replace(/\[data-bs-theme="dark"\]\s*{[\s\S]*?}/g, ''));
}

/**
 * Both themes from tokens.css (I-09.16): `light` is `:root`, `dark` is `:root` overlaid with the
 * `[data-bs-theme="dark"]` block, which is how the browser resolves them.
 */
export function parseThemes(css) {
  const light = parseTokens(css);
  const block = css.match(/\[data-bs-theme="dark"\]\s*{([\s\S]*?)}/)?.[1] || '';
  return { light, dark: { ...light, ...parseHexTokens(block) } };
}

function parseHexTokens(css) {
  const tokens = {};
  const re = /--(cs-[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\s*;/g;
  let match = re.exec(css);
  while (match) {
    tokens[match[1]] = match[2];
    match = re.exec(css);
  }
  return tokens;
}

function channels(hex) {
  let h = hex.replace('#', '');
  if (h.length === 3) h = h.split('').map((c) => c + c).join('');
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
}

function luminance(hex) {
  const [r, g, b] = channels(hex).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const TEXT = 4.5;      // WCAG 1.4.3 normal text
const UI = 3;          // WCAG 1.4.11 component boundaries

/** Foreground/background token pairs the UI actually uses, with the minimum ratio. */
export const PAIRS = [
  ...['cs-text', 'cs-text-muted', 'cs-primary', 'cs-primary-hover', 'cs-navy', 'cs-accent-text', 'cs-success',
    'cs-warning-text', 'cs-danger', 'cs-info', 'cs-dawn-text', 'cs-sync-text'].flatMap((fg) => [
    { fg, bg: 'cs-surface', min: TEXT },
    { fg, bg: 'cs-bg', min: TEXT },
  ]),
  { fg: 'cs-warning-text', bg: 'cs-warning-bg', min: TEXT },
  ...[['cs-info', 'cs-info-bg'], ['cs-success', 'cs-success-bg'], ['cs-danger', 'cs-danger-bg']]
    .flatMap(([fg, bg]) => [{ fg, bg, min: TEXT }, { fg: 'cs-text', bg, min: TEXT }]),   // alerts (DS-05)
  { fg: 'cs-text', bg: 'cs-warning-bg', min: TEXT },
  { fg: 'cs-primary', bg: 'cs-bg', min: TEXT },
  { fg: 'cs-primary', bg: 'cs-primary-subtle', min: TEXT },
  { fg: 'cs-text', bg: 'cs-primary-subtle', min: TEXT },
  ...['cs-primary', 'cs-primary-hover', 'cs-navy', 'cs-success', 'cs-danger', 'cs-info']
    .map((bg) => ({ fg: 'cs-on-primary', bg, min: TEXT })),
  { fg: 'cs-on-accent', bg: 'cs-accent', min: TEXT },
  { fg: 'cs-on-accent', bg: 'cs-dawn', min: TEXT },          // Dawn-filled CTA (DS-02 D7)
  { fg: 'cs-primary', bg: 'cs-surface-2', min: TEXT },
  { fg: 'cs-focus', bg: 'cs-surface', min: UI },           // focus ring (DS-04)
  { fg: 'cs-focus', bg: 'cs-bg', min: UI },
  { fg: 'cs-sync', bg: 'cs-surface', min: UI },            // score dial, alignment ring
  { fg: 'cs-dawn-text', bg: 'cs-surface-2', min: TEXT },
  { fg: 'cs-text-inverse', bg: 'cs-surface-inverse', min: TEXT },
  { fg: 'cs-text-inverse-muted', bg: 'cs-surface-inverse', min: TEXT },
  { fg: 'cs-link-inverse', bg: 'cs-surface-inverse', min: TEXT },
  { fg: 'cs-border-strong', bg: 'cs-surface', min: UI },
  { fg: 'cs-border-strong', bg: 'cs-bg', min: UI },
  { fg: 'cs-border-strong', bg: 'cs-surface-2', min: UI },  // form controls filled in Night (DS-11)
  { fg: 'cs-danger', bg: 'cs-surface-2', min: TEXT },       // field errors on filled panels
  { fg: 'cs-brand-azure', bg: 'cs-surface', min: UI },     // focus glow
  { fg: 'cs-text', bg: 'cs-surface-2', min: TEXT },
  ...[1, 2, 3, 4, 5, 6, 7, 8].map((n) => ({ fg: `cs-chart-${n}`, bg: 'cs-surface', min: UI })),
  { fg: 'cs-text-muted', bg: 'cs-surface-2', min: TEXT },
  { fg: 'cs-success', bg: 'cs-surface-2', min: TEXT },     // report status chips on value cards (I-02.10)
  { fg: 'cs-info', bg: 'cs-surface-2', min: TEXT },
];

/** [{fg, bg, min, ratio, ok}] for every pair; a missing token is a failure. */
export function checkPairs(tokens, pairs = PAIRS) {
  return pairs.map((pair) => {
    const fg = tokens[pair.fg];
    const bg = tokens[pair.bg];
    const ratio = fg && bg ? contrastRatio(fg, bg) : 0;
    return { ...pair, ratio: Math.round(ratio * 100) / 100, ok: ratio >= pair.min };
  });
}

/**
 * Worst case for white text on a photo under a scrim (I-04.20): the scrim `rgba(r, g, b, a)` composited over a pure
 * white patch of the image. Returns the contrast of white text on the result.
 */
export function scrimWorstCase(rgba) {
  const [r, g, b, a] = rgba.match(/rgba\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)/).slice(1).map(Number);
  const hex = `#${[r, g, b].map((c) => Math.round(c * a + 255 * (1 - a)).toString(16).padStart(2, '0')).join('')}`;
  return contrastRatio('#ffffff', hex);
}
