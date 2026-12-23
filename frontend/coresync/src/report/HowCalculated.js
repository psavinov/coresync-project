import { memo } from 'react';
import { useTranslation } from 'react-i18next';
import { formatDisplayDate } from '../util/dates';
import { formatNumber, formatPercent } from '../util/numbers';
import styles from './ReportPage.module.css';
import { helpPath } from '../help/pages';

// Defaults match backend report/rules.py; the report's `inputs_summary.rules` wins when present.
const DEFAULT_RULES = {
  ALIGNED_BAND: 0.05, PLANNED_WINDOW_DAYS: 30, DONE_WINDOW_DAYS: 30, PLANNED_WEIGHT: 0.25, GOAL_WEIGHT_NEUTRAL: 3,
  FOLLOW_THROUGH_WINDOW_DAYS: 28, STALE_AFTER_DAYS: 30, DUE_SOON_DAYS: 14, TOO_MANY_ONGOING_GOALS: 5, TOP_INSIGHTS: 3,
  SNOOZE_DAYS: 30, ALGORITHM_VERSION: '3.0', EFFORT_DEFAULT_MINUTES: 30, EFFORT_MAX_MINUTES: 240,
};

/** Minutes as hours with one decimal: 90 → "1.5 h". */
const hours = (t, minutes) => t('how.hours', { hours: formatNumber(minutes / 60, { maximumFractionDigits: 1 }) });

/** The effort sentence for one value, following the engine's basis (blend | planned | done | goals). */
export function effortWhy(t, basis, inputs, effort, unit = String) {
  const share = formatPercent(effort);
  const planned = { planned: unit(inputs.planned ?? 0), planned_total: unit(inputs.planned_total ?? 0) };
  const done = { done: unit(inputs.done ?? 0), done_total: unit(inputs.done_total ?? 0) };
  switch (basis) {
    case 'blend': return t('how.effort_blend', { ...planned, ...done, share });
    case 'planned': return t('how.effort_planned', { ...planned, share });
    case 'done': return t('how.effort_done', { ...done, share });
    default: return t('how.effort_goals', { goals: inputs.goals ?? 0, goals_total: inputs.goals_total ?? 0, share });
  }
}

/**
 * "How is this calculated?" (I-02.13, plans/02 §2.5 Traceability): collapsed by default. Explains the score,
 * effort, follow-through and thresholds in plain language with the user's own numbers from the engine's inputs,
 * so every number on the page can be traced.
 */
const HowCalculated = memo(function HowCalculated({ report, values }) {
  const { t } = useTranslation('report');
  const metrics = report.metrics || {};
  const rules = { ...DEFAULT_RULES, ...(report.inputs_summary?.rules || {}) };
  const ft = report.inputs_summary?.follow_through || {};
  const basis = metrics.effort_basis || 'goals';
  // I-02.26: reports saved with algorithm 2 counted occurrences, half planned and half done
  const version = String(report.algorithm_version || rules.ALGORITHM_VERSION);
  const byTime = !version.startsWith('2') && !version.startsWith('1');
  const unit = byTime ? (minutes) => hours(t, minutes) : undefined;
  const rows = values.filter((value) => metrics.by_value?.[value._id])
    .sort((a, b) => (b.weight || 0) - (a.weight || 0) || a.title.localeCompare(b.title));

  return (
    <details className={`${styles.card} ${styles.wide} ${styles.how}`}>
      <summary className={styles.howSummary}>{t('how.title')}</summary>
      <h3 className={styles.metricName}>{t('page.score')}</h3>
      <p className={styles.howText}>{t('how.score', { band: formatPercent(rules.ALIGNED_BAND) })}</p>
      {typeof metrics.alignment === 'number' && <p className={styles.howText}>{t('how.score_yours', { score: metrics.alignment })}</p>}
      <p className={styles.howText}><a href={helpPath('report-score')} target="_blank" rel="noreferrer">{t('form.learn_more', { ns: 'common' })}</a></p>

      <h3 className={styles.metricName}>{t('how.effort_title')}</h3>
      <p className={styles.howText}>{t(`how.${byTime ? 'basis' : 'basis_2'}.${basis}`, {
        planned_days: rules.PLANNED_WINDOW_DAYS, done_days: rules.DONE_WINDOW_DAYS, neutral: rules.GOAL_WEIGHT_NEUTRAL,
        planned_part: formatPercent(rules.PLANNED_WEIGHT), done_part: formatPercent(1 - rules.PLANNED_WEIGHT),
      })}{byTime && basis !== 'goals' && ` ${t('how.minutes', { minutes: rules.EFFORT_DEFAULT_MINUTES, hours: rules.EFFORT_MAX_MINUTES / 60 })}`}</p>
      {rows.length > 0 && (
        <ul className={styles.howList}>
          {rows.map((value) => {
            const item = metrics.by_value[value._id];
            const inputs = item.inputs || {};
            return (
              <li key={value._id}>
                <strong>{value.title}</strong>: {t('how.importance', {
                  weight: inputs.weight ?? value.weight, total: inputs.total_weight ?? 0, share: formatPercent(item.importance),
                })} {effortWhy(t, basis, inputs, item.effort, unit)}
              </li>
            );
          })}
        </ul>
      )}

      <h3 className={styles.metricName}>{t('page.follow_through')}</h3>
      <p className={styles.howText}>
        {typeof metrics.follow_through === 'number'
          ? t('how.follow_through', {
            done: ft.done ?? 0, expected: ft.expected ?? 0, share: formatPercent(metrics.follow_through),
            from: formatDisplayDate(ft.from), to: formatDisplayDate(ft.to),
          })
          : t('how.follow_through_none', { days: rules.FOLLOW_THROUGH_WINDOW_DAYS })}
      </p>

      <h3 className={styles.metricName}>{t('how.rules_title')}</h3>
      <ul className={styles.howList}>
        <li>{t('how.rule_top', { count: rules.TOP_INSIGHTS })}</li>
        <li>{t('how.rule_stale', { days: rules.STALE_AFTER_DAYS })}</li>
        <li>{t('how.rule_due_soon', { days: rules.DUE_SOON_DAYS })}</li>
        <li>{t('how.rule_ongoing', { count: rules.TOO_MANY_ONGOING_GOALS })}</li>
        <li>{t('how.rule_hide', { days: rules.SNOOZE_DAYS })}</li>
      </ul>
      <p className={styles.help}>{t('how.version', { version })}</p>
    </details>
  );
});

export default HowCalculated;
