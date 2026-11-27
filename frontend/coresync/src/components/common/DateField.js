import { formatIsoDay } from '../../util/dates';

/** "YYYY-MM-DD" → a local Date at midnight, or null for an empty / invalid value. */
export function parseIsoDay(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || '');
  if (!match) return null;
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * A native date field (I-04.19, WCAG 2.1.1): typeable and keyboard-operable on desktop, the OS picker on phones.
 * Replaces the click-only day-picker popover. `value` / `onChange` use Date objects (or null); `min` / `max` too.
 * Other props (id, className, aria-*, validation props) go to the <input>.
 */
export default function DateField({ value, onChange, min, max, ...rest }) {
  return (
    <input
      type="date"
      className="form-control"
      {...rest}
      value={formatIsoDay(value)}
      min={min ? formatIsoDay(min) : undefined}
      max={max ? formatIsoDay(max) : undefined}
      onChange={(event) => onChange(parseIsoDay(event.target.value))}
    />
  );
}
