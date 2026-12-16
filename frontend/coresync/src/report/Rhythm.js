import { memo } from 'react';
import { useTranslation } from 'react-i18next';
import { addDays, differenceInCalendarDays, startOfWeek } from 'date-fns';
import { activeLanguage } from '../i18n';
import { formatDisplayDate, toDate, weekStartsOn } from '../util/dates';
import { formatPercent } from '../util/numbers';
import EmptyState from '../components/common/EmptyState';
import styles from './ReportPage.module.css';

/** One day's state: nothing planned · all done · partly done · skipped (a decision) · missed (silence) · today. */
export function dayState(expected, done, skipped, isToday = false) {
  if (!expected) return 'none';
  if (done >= expected) return 'all';
  if (done > 0) return 'part';
  if (skipped > 0) return 'skipped';
  return isToday ? 'today' : 'missed';
}

/**
 * The heatmap grid: weeks as columns (starting on the locale's first weekday), weekdays as rows. Cells outside the
 * rhythm window are null. Each cell: {date, expected, done, skipped, state}.
 */
export function heatmapGrid(rhythm, firstDay = weekStartsOn()) {
  const from = toDate(rhythm.from);
  const to = toDate(rhythm.to);
  const gridStart = startOfWeek(from, { weekStartsOn: firstDay });
  const weeks = Math.floor(differenceInCalendarDays(to, gridStart) / 7) + 1;
  const { expected = [], done = [], skipped = [] } = rhythm.days || {};
  return Array.from({ length: 7 }, (_, row) => Array.from({ length: weeks }, (__, col) => {
    const date = addDays(gridStart, col * 7 + row);
    const i = differenceInCalendarDays(date, from);
    if (i < 0 || date > to) return null;
    return { date, expected: expected[i] || 0, done: done[i] || 0, skipped: skipped[i] || 0,
      state: dayState(expected[i], done[i], skipped[i], i === expected.length - 1) };
  }));
}

const STATES = ['all', 'part', 'skipped', 'missed', 'none'];
const NARROW = 'narrow';

function weekdayName(index, lang, style = 'long') {
  // 2024-01-01 was a Monday: index 0 = Monday, as the backend counts
  return new Intl.DateTimeFormat(lang, { weekday: style }).format(new Date(2024, 0, 1 + index));
}

function cellText(t, cell) {
  const date = formatDisplayDate(cell.date);
  if (!cell.expected) return t('rhythm.cell_none', { date });
  return t('rhythm.cell', { date, done: cell.done, expected: cell.expected })
    + (cell.skipped ? ` ${t('rhythm.cell_skipped', { count: cell.skipped })}` : '');
}

/** The plain sentences under the heatmap; each one only when the data says something. */
export function rhythmSentences(t, rhythm, lang = activeLanguage()) {
  const out = [];
  const wd = rhythm.by_weekday || [];
  if (rhythm.best_weekday != null && rhythm.weak_weekday != null) {
    const best = wd[rhythm.best_weekday];
    const weak = wd[rhythm.weak_weekday];
    out.push(t('rhythm.weekdays', {
      best: weekdayName(rhythm.best_weekday, lang), best_done: best.done, best_expected: best.expected,
      weak: weekdayName(rhythm.weak_weekday, lang), weak_done: weak.done, weak_expected: weak.expected,
    }));
  }
  if (rhythm.top_action) out.push(t('rhythm.top_action', { title: rhythm.top_action.title, done: rhythm.top_action.done, expected: rhythm.top_action.expected }));
  if (rhythm.weak_action) out.push(t('rhythm.weak_action', { title: rhythm.weak_action.title, done: rhythm.weak_action.done, expected: rhythm.weak_action.expected }));
  const { recent, before, days } = rhythm.periods || {};
  if (typeof recent?.rate === 'number') {
    out.push(typeof before?.rate === 'number'
      ? t('rhythm.periods', { days, recent: formatPercent(recent.rate), before: formatPercent(before.rate) })
      : t('rhythm.period', { days, recent: formatPercent(recent.rate) }));
  }
  return out;
}

/**
 * "Your rhythm" (RP-03): the last 12 weeks of check-ins as a calendar heatmap (a real table: weekday row headers,
 * one cell per day with its counts as text; state shown by shape as well as colour), then up to four plain sentences:
 * strongest and weakest weekday, most reliable and most missed action, this period against the one before.
 */
const Rhythm = memo(function Rhythm({ rhythm }) {
  const { t } = useTranslation('report');
  if (!rhythm?.days) return null;
  const lang = activeLanguage();
  const firstDay = weekStartsOn(lang);
  const grid = heatmapGrid(rhythm, firstDay);
  const sentences = rhythmSentences(t, rhythm, lang);
  const planned = (rhythm.days.expected || []).some(Boolean);
  return (
    <section aria-labelledby="report-rhythm" className={`${styles.card} ${styles.wide}`}>
      <h2 id="report-rhythm" className={styles.cardTitle}>{t('rhythm.title')}</h2>
      {planned ? (
        <>
          <div className={styles.heatmapScroll}>
            <table className={styles.heatmap}>
              <caption className="visually-hidden">{t('rhythm.caption', { weeks: grid[0].length })}</caption>
              <tbody>
                {grid.map((row, r) => {
                  const weekday = (firstDay + 6 + r) % 7;      // grid row → Monday-based index
                  return (
                    <tr key={weekday}>
                      <th scope="row" className={styles.heatmapDay}>
                        <span aria-hidden="true">{weekdayName(weekday, lang, NARROW)}</span>
                        <span className="visually-hidden">{weekdayName(weekday, lang)}</span>
                      </th>
                      {row.map((cell, c) => (
                        <td key={c} className={cell ? `${styles.heat} ${styles[`heat_${cell.state}`]}` : styles.heatOut}
                          title={cell ? cellText(t, cell) : undefined}>
                          {cell && <span className="visually-hidden">{cellText(t, cell)}</span>}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <ul className={styles.heatLegend} aria-hidden="true">
            {STATES.map((state) => (
              <li key={state}><span className={`${styles.heat} ${styles[`heat_${state}`]}`} />{t(`rhythm.state.${state}`)}</li>
            ))}
          </ul>
          {sentences.length > 0 && (
            <ul className={styles.howList}>{sentences.map((text) => <li key={text}>{text}</li>)}</ul>
          )}
        </>
      ) : <EmptyState compact>{t('rhythm.empty')}</EmptyState>}
    </section>
  );
});

export default Rhythm;
