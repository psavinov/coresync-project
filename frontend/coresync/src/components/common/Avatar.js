import { useMemo } from 'react';
import { useTheme } from '../../theme/ThemeContext';
import { accentFor, PALETTE_ACCENTS } from '../../theme/valuePalette';

/**
 * Avatars (I-05.13, plans/05 §5.3): an uploaded picture when there is one, otherwise a generated pattern.
 *
 * The pattern is deterministic: a 5×5 grid, mirrored left–right, whose cells come from a 32-bit FNV-1a hash of
 * `seed` (the user id; for other people an opaque reference). Same seed → same pattern, everywhere and forever.
 * It is drawn in the user's favourite value colour (`avatar_color`, theme accent for contrast); without values a
 * palette colour picked by the same hash.
 */
const GRID = 5;
const PALETTE = Object.keys(PALETTE_ACCENTS);

export function hashSeed(seed) {
  let h = 0x811c9dc5;
  const text = String(seed ?? '');
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** The filled cells as [row, column] pairs; columns 3–4 mirror 1–0. Never empty. */
export function avatarCells(seed) {
  const h = hashSeed(seed);
  const cells = [];
  for (let row = 0; row < GRID; row += 1) {
    for (let col = 0; col < 3; col += 1) {
      if ((h >>> (row * 3 + col)) & 1) {
        cells.push([row, col]);
        if (col < 2) cells.push([row, GRID - 1 - col]);
      }
    }
  }
  return cells.length ? cells : [[2, 2]];
}

export function fallbackColor(seed) {
  return PALETTE[(hashSeed(seed) >>> 16) % PALETTE.length];
}

function Avatar({ seed, color, imageUrl, size = 32, label, className = '' }) {
  const { resolved = 'light' } = useTheme() || {};
  const cells = useMemo(() => avatarCells(seed), [seed]);
  const fill = accentFor(color || fallbackColor(seed), resolved);
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true };
  if (imageUrl) {
    return <img src={imageUrl} alt={label || ''} width={size} height={size} className={`rounded-circle ${className}`} />;
  }
  const unit = 100 / (GRID + 2);
  return (
    <svg viewBox="0 0 100 100" width={size} height={size} className={`rounded-circle flex-shrink-0 ${className}`}
      data-testid="generated-avatar" {...a11y}>
      <circle cx="50" cy="50" r="50" fill={fill} fillOpacity="0.16" />
      {cells.map(([row, col]) => (
        <rect key={`${row}-${col}`} x={unit * (col + 1)} y={unit * (row + 1)} width={unit} height={unit} rx={unit / 4}
          fill={fill} />
      ))}
    </svg>
  );
}

export default Avatar;
