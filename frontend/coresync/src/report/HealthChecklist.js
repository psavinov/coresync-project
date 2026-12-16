import { memo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import styles from './ReportPage.module.css';

/** The goal problems the checklist lists (plans/02 §2.5 "Goal health checklist"), most urgent first. */
export const CHECKLIST_CODES = ['GOALS_OVERDUE', 'GOALS_DUE_SOON', 'GOALS_WITHOUT_TARGETS', 'GOALS_NO_ACTIONS', 'GOALS_STALE'];

const FIX = {
  GOALS_OVERDUE: { labelKey: 'cta.update_deadline', search: '?edit=deadline' },
  GOALS_DUE_SOON: { labelKey: 'cta.open_goal', search: '' },
  GOALS_WITHOUT_TARGETS: { labelKey: 'cta.add_targets', search: '?edit=targets' },
  GOALS_NO_ACTIONS: { labelKey: 'cta.plan_action', search: '?edit=action&level=min' },
  GOALS_STALE: { labelKey: 'cta.open_goal', search: '' },
};

/** One row per (insight, goal) for the checklist codes, in CHECKLIST_CODES order; goals no longer loaded are skipped. */
export function checklistRows(problems, goals) {
  const byId = new Map(goals.map((goal) => [goal._id, goal]));
  return CHECKLIST_CODES.flatMap((code) => {
    const insight = problems.find((item) => item.code === code);
    if (!insight) return [];
    return insight.entity_ids.filter((id) => byId.has(id)).map((id) => ({ code, goal: byId.get(id), params: insight.params }));
  });
}

function problemText(t, row) {
  if (row.code === 'GOALS_WITHOUT_TARGETS') {
    const levels = (row.params.missing?.[row.goal._id] || []).map((level) => t(`checklist.level.${level}`)).join(', ');
    return t('checklist.targets', { levels });
  }
  return t(`checklist.${row.code.toLowerCase()}`, { days: row.params.days });
}

/**
 * Goal health checklist (I-02.11): every goal problem the engine found is a row with a Fix button that opens the
 * goal page with the right editor already open (`?edit=…`, see GoalDetail). Overdue goals can also be marked
 * achieved from here. "Hide for 30 days" dismisses that one goal from that one insight (I-02.16).
 * `readOnly` (a saved report, RP-01): no buttons; a goal that no longer exists is named without a link.
 */
const HealthChecklist = memo(function HealthChecklist({ problems = [], goals = [], onHide, onAchieve, readOnly = false }) {
  const { t } = useTranslation('report');
  const rows = checklistRows(problems, goals);
  return (
    <section aria-labelledby="report-checklist" className={styles.card}>
      <h2 id="report-checklist" className={styles.cardTitle}>{t('checklist.title')}</h2>
      {rows.length ? (
        <ul className={styles.checklist}>
          {rows.map((row) => {
            const fix = FIX[row.code];
            const text = problemText(t, row);
            return (
              <li key={`${row.code}-${row.goal._id}`} className={styles.step}>
                <span className={styles.stepText}>
                  <Icon name="warning" className="me-1 text-muted" />
                  {row.goal.gone ? row.goal.title : <Link to={`/app/goals/${row.goal._id}`}>{row.goal.title}</Link>}: {text}
                </span>
                {!readOnly && <span className={`${styles.stepButtons} cs-gap`}>
                  <Link className="btn btn-secondary btn-sm" to={`/app/goals/${row.goal._id}${fix.search}`}
                    aria-label={`${t(fix.labelKey)}: ${row.goal.title}`}>{t(fix.labelKey)}</Link>
                  {row.code === 'GOALS_OVERDUE' && (
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => onAchieve(row.goal)}
                      aria-label={`${t('checklist.achieve')}: ${row.goal.title}`}>{t('checklist.achieve')}</button>
                  )}
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => onHide(row.code, row.goal._id)}
                    aria-label={t('page.hide_named', { text: `${row.goal.title}: ${text}` })}>{t('page.hide')}</button>
                </span>}
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="m-0"><Icon name="check" className="me-1 text-success" />{t('checklist.healthy')}</p>
      )}
    </section>
  );
});

export default HealthChecklist;
