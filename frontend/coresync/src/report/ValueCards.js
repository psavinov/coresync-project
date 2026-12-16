import { memo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { formatPercent } from '../util/numbers';
import ExplainValue from './ExplainValue';
import styles from './ReportPage.module.css';
import EmptyState from '../components/common/EmptyState';

/** Engine status → the report's status keys, chip icon and CTA (plans/02 §2.5 "Values"). */
export const STATUS = {
  aligned: { key: 'aligned', icon: 'check', cta: null },
  needs_attention: { key: 'under', icon: 'warning', cta: 'cta.plan_action' },
  over_invested: { key: 'over', icon: 'trend-up', cta: 'cta.review_importance' },
  none: { key: 'none', icon: 'info', cta: 'cta.add_goal' },
};

/**
 * Per-week follow-through bars (RP-03): `weeks` is [[done, expected], …] oldest first. A planned week with nothing done
 * is an empty outlined bar, a week with nothing planned a short dash; the numbers are in the accessible name.
 */
function Sparkline({ weeks }) {
  const { t } = useTranslation('report');
  const label = weeks.map(([done, expected]) => (expected ? `${done}/${expected}` : '–')).join(', ');
  return (
    <svg className={styles.spark} viewBox={`0 0 ${weeks.length * 6} 20`} role="img" preserveAspectRatio="none"
      aria-label={t('values.spark', { counts: label })}>
      {weeks.map(([done, expected], i) => {
        if (!expected) return <rect key={i} x={i * 6} y={9} width="4" height="2" className={styles.sparkOff} />;
        const h = Math.max(2, (Math.min(done, expected) / expected) * 18);
        return (
          <g key={i}>
            <rect x={i * 6 + 0.5} y={2.5} width="3" height="17" className={styles.sparkFrame} />
            {done > 0 && <rect x={i * 6} y={20 - h} width="4" height={h} className={styles.sparkOn} />}
          </g>
        );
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
 * plain-language explanation (+ an AI "Explain" draft with the user's numbers, I-16.08), how much of the value's plan
 * was done (RP-03: "7 of 12 done" over the follow-through window, and done ÷ planned per week for 8 weeks; `rhythm` is
 * the report's `rhythm.by_value`), and a CTA for the status. `readOnly` (a saved report, RP-01): no CTA and no AI draft;
 * Without `rhythm` (a saved report) the follow-through line is left out. `points` (RP-02): rounded points each value costs the score, shown next to
 * the chip, so the list reads as what to look at first; a card is the target of the points list's links.
 */
const ValueCards = memo(function ValueCards({ values, byValue = {}, rhythm = null, points = null, readOnly = false }) {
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
            const follow = rhythm?.[value._id];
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
                  {follow && (
                    <span className={styles.sparkWrap}>
                      <span className={styles.help}>{follow.expected
                        ? t('values.follow', { done: follow.done, expected: follow.expected })
                        : t('values.follow_none')}</span>
                      <Sparkline weeks={follow.weekly} />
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
