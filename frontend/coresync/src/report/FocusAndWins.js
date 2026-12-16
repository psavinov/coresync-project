import { memo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import styles from './ReportPage.module.css';

export const IMPORTANCE_LEVELS = [1, 2, 3, 4, 5];

/** Open goals per importance level 1–5. */
export function importanceDistribution(goals) {
  const counts = Object.fromEntries(IMPORTANCE_LEVELS.map((level) => [level, 0]));
  for (const goal of goals) if (!goal.achieved && counts[goal.weight] !== undefined) counts[goal.weight] += 1;
  return counts;
}

/** Open goals without a deadline, per value (values with none are left out), most first. */
export function ongoingPerValue(values, goals) {
  return values
    .map((value) => ({ value, count: goals.filter((g) => g.value_id === value._id && !g.deadline && !g.achieved).length }))
    .filter((row) => row.count > 0)
    .sort((a, b) => b.count - a.count || a.value.title.localeCompare(b.value.title));
}

// The FOCUS insight's reasons → the advice text (report.json `insight.*`).
const ADVICE = {
  many_high_priority_goals: 'many_high_priority_goals',
  many_low_priority_values: 'many_low_priority_values',
  many_low_priority_goals: 'many_low_priority_goals',
  too_many_ongoing_goals: 'too_many_ongoing',
};

/**
 * Focus (I-02.12): the one section that replaces the three old priority warnings: how open goals spread over
 * importance 1–5 (a small bar chart with a figcaption and the numbers as a table in <details>), ongoing goals per
 * value, and one piece of advice when the engine's FOCUS insight says the spread is extreme.
 */
export const FocusSection = memo(function FocusSection({ values, goals, focus }) {
  const { t } = useTranslation('report');
  const counts = importanceDistribution(goals);
  const max = Math.max(1, ...Object.values(counts));
  const ongoing = ongoingPerValue(values, goals);
  const reason = focus?.params?.reasons?.find((item) => ADVICE[item]);
  return (
    <section aria-labelledby="report-focus" className={styles.card}>
      <h2 id="report-focus" className={styles.cardTitle}>{t('focus.title')}</h2>
      {reason && (
        <p className={styles.advice}>
          <Icon name="info" className="me-1" />
          <strong>{t(`insight.${ADVICE[reason]}.title`)}.</strong> {t(`insight.${ADVICE[reason]}.body`)}
        </p>
      )}
      <figure className={`m-0 ${styles.chart}`}>
        <div className={styles.histogram} aria-hidden="true">
          {IMPORTANCE_LEVELS.map((level) => (
            <div key={level} className={styles.histColumn}>
              <span className={styles.histCount}>{counts[level]}</span>
              <span className={styles.histBar} style={{ height: `${(counts[level] / max) * 100}%` }} />
              <span className={styles.histLabel}>{level}</span>
            </div>
          ))}
        </div>
        <figcaption className={styles.help}>{t('focus.caption')}</figcaption>
        <details className={styles.details}>
          <summary className={styles.detailsSummary}>{t('focus.show_numbers')}</summary>
          <table className="table table-sm w-auto mb-0">
            <thead><tr><th scope="col">{t('focus.importance')}</th><th scope="col">{t('focus.goals')}</th></tr></thead>
            <tbody>
              {IMPORTANCE_LEVELS.map((level) => <tr key={level}><td>{level}</td><td>{counts[level]}</td></tr>)}
            </tbody>
          </table>
        </details>
      </figure>
      <h3 className={styles.metricName}>{t('focus.ongoing')}</h3>
      {ongoing.length ? (
        <ul className={styles.plainList}>
          {ongoing.map(({ value, count }) => (
            <li key={value._id}><Link to={`/app/values/${value._id}`}>{value.title}</Link>: {t('focus.ongoing_count', { count })}</li>
          ))}
        </ul>
      ) : <p className={styles.help}>{t('focus.ongoing_none')}</p>}
    </section>
  );
});

/** Wins (I-02.12): goals achieved in the engine's wins window and the current check-in streak (`null`: not shown,
 *  e.g. on a saved report, RP-01). */
export const WinsSection = memo(function WinsSection({ wins, goals, streak }) {
  const { t } = useTranslation('report');
  const win = wins.find((item) => item.code === 'WINS');
  const byId = new Map(goals.map((goal) => [goal._id, goal]));
  const achieved = (win?.entity_ids || []).map((id) => byId.get(id)).filter(Boolean);
  return (
    <section aria-labelledby="report-wins" className={styles.card}>
      <h2 id="report-wins" className={styles.cardTitle}>{t('wins.title')}</h2>
      {streak !== null && (
        <p className="mb-2"><Icon name="sparkles" className="me-1" />
          {streak ? t('wins.streak', { count: streak }) : t('wins.streak_none')}</p>
      )}
      {achieved.length ? (
        <>
          <p className="mb-1">{t('wins.achieved', { count: achieved.length, days: win.params?.days ?? 30 })}</p>
          <ul className={styles.plainList}>
            {achieved.map((goal) => (
              <li key={goal._id}><Icon name="check" className="me-1 text-success" />
                {goal.gone ? goal.title : <Link to={`/app/goals/${goal._id}`}>{goal.title}</Link>}</li>
            ))}
          </ul>
        </>
      ) : <p className={styles.help}>{t('wins.none')}</p>}
    </section>
  );
});
