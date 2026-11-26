import { memo, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { differenceInCalendarDays, subDays } from 'date-fns';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { getActionLogsAPICall } from '../util/api/actionLog.api';
import { formatDisplayDateTime, formatIsoDay, toDate } from '../util/dates';
import { normalizeRepeatRule } from './ActionEditor';
import styles from './GoalDetail.module.css';

export const LEVELS = ['min', 'mid', 'max'];
const WEEKS = 4;

/** "due_in" / "due_today" / "overdue" / "none" with the day count, for the countdown. */
export function deadlineState(deadline, today = new Date()) {
  const date = toDate(deadline);
  if (!date) return { key: 'none', days: 0 };
  const days = differenceInCalendarDays(date, today);
  if (days > 0) return { key: 'due_in', days };
  if (days === 0) return { key: 'due_today', days };
  return { key: 'overdue', days: -days };
}

/** Clicking the top reached step steps back down one level; any other step becomes the reached level. */
export function nextReached(current, level) {
  if (current === level) {
    const index = LEVELS.indexOf(level);
    return index > 0 ? LEVELS[index - 1] : null;
  }
  return level;
}

/** Done check-ins per rolling 7-day week, oldest first, for the last WEEKS weeks ending today. */
export function weeklyDone(logs, actionId, today = new Date()) {
  const counts = Array(WEEKS).fill(0);
  for (const log of logs) {
    if (log.action_id !== actionId || log.status !== 'done') continue;
    const ago = differenceInCalendarDays(today, toDate(log.occurrence_date));
    const week = Math.floor(ago / 7);
    if (ago >= 0 && week < WEEKS) counts[WEEKS - 1 - week] += 1;
  }
  return counts;
}

function Schedule({ action }) {
  const { t } = useTranslation('canvas');
  if (!action.repeat) return <>{formatDisplayDateTime(action.start_date)}</>;
  return <>{t(`action.repeat.${normalizeRepeatRule(action.repeat_rule)}`)}</>;
}

/**
 * Top of /app/goals/:goalId (I-04.09): the targets ladder (Minimum → Target → Stretch, stored as `goal.reached`),
 * a deadline countdown, and each level's actions with their schedule and the last 4 weeks of check-ins.
 */
const GoalDetail = memo(function GoalDetail({ goal, actions, updateGoal }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const [logs, setLogs] = useState([]);
  const [saving, setSaving] = useState(false);
  const userId = profile?._id;
  const token = profile?.token;
  const reachedIndex = LEVELS.indexOf(goal.reached || '');
  const deadline = deadlineState(goal.deadline);
  const actionIds = useMemo(() => actions.map((a) => a._id).join(','), [actions]);

  useEffect(() => {
    if (!userId || !actionIds) return;
    const today = new Date();
    getActionLogsAPICall(userId, formatIsoDay(subDays(today, WEEKS * 7 - 1)), formatIsoDay(today), token,
      (data) => setLogs(Array.isArray(data) ? data : []), () => setLogs([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, actionIds]);

  const climb = (level) => {
    setSaving(true);
    updateGoal(userId, goal._id, { reached: nextReached(goal.reached || null, level) }, token,
      () => setSaving(false),
      (error) => { setSaving(false); toast.error(error, t('goal.update_failed')); });
  };

  return (
    <section aria-labelledby="goal-detail-title" className="p-3">
      <h2 id="goal-detail-title" className="h5">{goal.title}</h2>
      <p className={deadline.key === 'overdue' && !goal.achieved ? 'text-danger' : 'text-muted'}>
        <Icon name="calendar" className="me-1" />
        {t(`ladder.deadline.${deadline.key}`, { count: deadline.days })}
      </p>
      <h3 className="h6">{t('ladder.title')}</h3>
      <ol className={styles.ladder}>
        {LEVELS.map((level, index) => {
          const reached = index <= reachedIndex;
          const levelActions = actions.filter((action) => action.type === level);
          return (
            <li key={level} className={`${styles.step} ${reached ? styles.stepReached : ''}`}>
              <p className={styles.stepName}>
                {reached && <Icon name="check" className="me-1" />}{t(`target.${level}`)}
              </p>
              <p className={styles.stepText}>{goal[level] || t('ladder.no_target')}</p>
              <button type="button" className={`btn btn-sm ${reached ? 'btn-success' : 'btn-outline-secondary'}`}
                aria-pressed={reached} disabled={saving}
                onClick={() => climb(level)}>
                {t(reached ? 'ladder.reached' : 'ladder.mark', { level: t(`target.${level}`) })}
              </button>
              {levelActions.length > 0 ? (
                <ul className="list-unstyled m-0">
                  {levelActions.map((action) => {
                    const weeks = weeklyDone(logs, action._id);
                    return (
                      <li key={action._id} className="mb-2">
                        <span className="d-block">{action.summary}</span>
                        <small className="text-muted d-block"><Schedule action={action} /></small>
                        <span className={styles.weeks} role="img"
                          aria-label={t('ladder.weeks', { counts: weeks.join(', ') })}>
                          {weeks.map((n, i) => <span key={i} className={`${styles.week} ${n ? styles.weekDone : ''}`}>{n}</span>)}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              ) : <small className="text-muted">{t('ladder.no_actions')}</small>}
            </li>
          );
        })}
      </ol>
    </section>
  );
});

export default GoalDetail;
