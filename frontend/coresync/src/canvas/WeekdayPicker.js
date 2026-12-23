import { useTranslation } from 'react-i18next';
import { weekStartsOn } from '../util/dates';

const WEEK = [0, 1, 2, 3, 4, 5, 6];

/** The days of a weekly or every-2-weeks action (I-04.31): toggle buttons in the locale's week order; one stays on. */
export default function WeekdayPicker({ value, onChange }) {
  const { t } = useTranslation('canvas');
  const first = (weekStartsOn() + 6) % 7;             // date-fns counts from Sunday, the API from Monday
  const toggle = (day) => {
    const next = value.includes(day) ? value.filter((item) => item !== day) : [...value, day].sort((a, b) => a - b);
    if (next.length) onChange(next);
  };
  return (
    <div role="group" aria-label={t('action.editor.weekdays')} className="d-flex flex-wrap gap-1 mt-2">
      {WEEK.map((offset) => (first + offset) % 7).map((day) => (
        <button key={day} type="button" aria-pressed={value.includes(day)} onClick={() => toggle(day)}
          className={`btn btn-sm ${value.includes(day) ? 'btn-primary' : 'btn-secondary'}`}>
          {t(`action.editor.weekday_short.${day}`)}
        </button>
      ))}
    </div>
  );
}
