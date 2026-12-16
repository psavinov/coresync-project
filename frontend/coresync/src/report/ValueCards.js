import { memo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { differenceInCalendarDays } from 'date-fns';
import Icon from '../components/common/Icon';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { toDate } from '../util/dates';
import { formatPercent } from '../util/numbers';
import ExplainValue from './ExplainValue';
import styles from './ReportPage.module.css';
import EmptyState from '../components/common/EmptyState';

export const SPARK_WEEKS = 8;

/** Engine status → the report's status keys, chip icon and CTA (plans/02 §2.5 "Values"). */
const STATUS = {
  aligned: { key: 'aligned', icon: 'check', cta: null },
  needs_attention: { key: 'under', icon: 'warning', cta: 'cta.plan_action' },
  over_invested: { key: 'over', icon: 'trend-up', cta: 'cta.review_importance' },
  none: { key: 'none', icon: 'info', cta: 'cta.add_goal' },
};

/** Done check-ins per value per rolling 7-day week, oldest first, for the last SPARK_WEEKS weeks ending today. */
export function weeklyDoneByValue(logs, today = new Date()) {
  const byValue = {};
  for (const log of logs) {
    if (log.status !== 'done') continue;
    const ago = differenceInCalendarDays(today, toDate(log.occurrence_date));
    const week = Math.floor(ago / 7);
    if (ago < 0 || week >= SPARK_WEEKS) continue;
    byValue[log.value_id] = byValue[log.value_id] || Array(SPARK_WEEKS).fill(0);
    byValue[log.value_id][SPARK_WEEKS - 1 - week] += 1;
  }
  return byValue;
}

/** A tiny bar sparkline; the numbers are in its accessible name. */
function Sparkline({ counts }) {
  const { t } = useTranslation('report');
  const max = Math.max(1, ...counts);
  return (
    <svg className={styles.spark} viewBox={`0 0 ${counts.length * 6} 20`} role="img" preserveAspectRatio="none"
      aria-label={t('values.spark', { counts: counts.join(', ') })}>
      {counts.map((n, i) => {
        const h = n ? Math.max(2, (n / max) * 20) : 1;
        return <rect key={i} x={i * 6} y={20 - h} width="4" height={h} className={n ? styles.sparkOn : styles.sparkOff} />;
      })}
    </svg>
  );
}

function Bar({ label, share, className }) {
  return (
    <div className={styles.barRow}>
      <span className={styles.barLabel}>{label}</span>
      <span className={styles.barTrack} aria-hidden="true">
        <span className={`${styles.bar} ${className}`} style={{ width: `${Math.round(share * 100)}%` }} />
      </span>
      <span className={styles.barValue}>{formatPercent(share)}</span>
    </div>
  );
}

/**
 * Report value cards (I-02.10): one per value, most important first. Importance share vs. effort share as two
 * labelled bars (the percentages are text, so the bars are decorative), a status chip with icon + text, the
 * plain-language explanation (+ an AI "Explain" draft with the user's numbers, I-16.08), weekly done check-ins for
 * the last 8 weeks, and a CTA for the status. `readOnly` (a saved report, RP-01): no CTA and no AI draft;
 * `weekly={null}` leaves the sparkline out. `points` (RP-02): rounded points each value costs the score, shown next to
 * the chip, so the list reads as what to look at first; a card is the target of the points list's links.
 */
const ValueCards = memo(function ValueCards({ values, byValue = {}, weekly = {}, points = null, readOnly = false }) {
  const { t } = useTranslation('report');
  const { t: tc } = useTranslation('canvas');
  const { resolved: theme } = useTheme();
  const rows = values.filter((value) => byValue[value._id])
    .sort((a, b) => (b.weight || 0) - (a.weight || 0) || a.title.localeCompare(b.title));

  return (
    <section aria-labelledby="report-values" className={styles.card}>
      <h2 id="report-values" className={styles.cardTitle}>{t('values.title')}</h2>
      {rows.length ? (
        <ul className={styles.valueList}>
          {rows.map((value) => {
            const metrics = byValue[value._id];
            const status = STATUS[metrics.status] || STATUS.none;
            const counts = weekly ? weekly[value._id] || Array(SPARK_WEEKS).fill(0) : null;
            return (
              <li key={value._id} id={`report-value-${value._id}`} tabIndex={-1} className={styles.valueCard}
                style={valueColorVars(value.color, theme)}>
                <div className={styles.valueHead}>
                  <h3 className={styles.valueTitle}>{value.title}</h3>
                  <span className="d-inline-flex flex-wrap align-items-center gap-2">
                    {status.key !== 'aligned' && points?.[value._id] > 0 && (
                      <span className={styles.valuePoints}>{t('values.points', { count: points[value._id] })}</span>
                    )}
                    <span className={`${styles.chip} ${styles[`chip_${status.key}`]}`}>
                      <Icon name={status.icon} className="me-1" />{t(`overview.status.${status.key}`)}
                    </span>
                  </span>
                </div>
                <Bar label={t('values.importance')} share={metrics.importance} className={styles.barImportance} />
                <Bar label={t('values.effort')} share={metrics.effort} className={styles.barEffort} />
                <p className={styles.help}>{t(`overview.explain.${status.key}`)}</p>
                {!readOnly && <ExplainValue value={value} />}
                <div className={styles.valueFoot}>
                  {counts && (
                    <span className={styles.sparkWrap}>
                      <span className={styles.help}>{t('values.spark_label')}</span>
                      <Sparkline counts={counts} />
                    </span>
                  )}
                  {status.cta && !readOnly && (
                    <Link className="btn btn-secondary btn-sm"
                      to={status.key === 'over' ? '/app/values' : `/app/values/${value._id}`}
                      aria-label={`${t(status.cta)}: ${value.title}`}>{t(status.cta)}</Link>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <EmptyState illustration="values" action={<Link className="btn btn-secondary" to="/app/values">{tc('value.empty_cta')}</Link>}>
          {t('values.empty')}
        </EmptyState>
      )}
    </section>
  );
});

export default ValueCards;
