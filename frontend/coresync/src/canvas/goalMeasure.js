import { formatNumber } from '../util/numbers';
import { LEVELS } from './ActionItem';

/** "20 runs", or '' when the level has no number (I-04.33). */
export const levelNumber = (measure, level) => (measure?.[level] ? `${formatNumber(measure[level])} ${measure.unit}` : '');

/** The first level number still ahead of `total`, or null when every one is reached. */
export function nextNumber(measure, total) {
  return LEVELS.map((level) => measure[level]).find((number) => number && number > total) || null;
}

/** "7,5" or "7.5" → 7.5; '' → null; anything that isn't a number above 0 → NaN. */
export function parseAmount(text) {
  const clean = String(text ?? '').trim().replace(',', '.');
  if (!clean) return null;
  const number = Number(clean);
  return number > 0 ? number : NaN;
}

/** The editor's fields → `goals.measure`, or the key of what is wrong: { measure } | { problem, field }. */
export function readMeasure({ unit, ...levels }) {
  const numbers = LEVELS.map((level) => [level, parseAmount(levels[level])]);
  if (!unit.trim()) return { problem: 'unit', field: 'measure-unit' };
  const bad = numbers.find(([, number]) => Number.isNaN(number));
  if (bad) return { problem: 'number', field: `measure-${bad[0]}` };
  const set = numbers.filter(([, number]) => number !== null);
  if (!set.length) return { problem: 'none', field: 'measure-min' };
  const lower = set.find(([, number], index) => index > 0 && number <= set[index - 1][1]);
  if (lower) return { problem: 'order', field: `measure-${lower[0]}` };
  return { measure: { unit: unit.trim(), ...Object.fromEntries(numbers) } };
}
