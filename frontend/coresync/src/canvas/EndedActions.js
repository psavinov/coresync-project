import { useTranslation } from 'react-i18next';
import { differenceInCalendarDays } from 'date-fns';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { endedOn, formatDisplayDate } from '../util/dates';
import styles from './TodayView.module.css';

export const RECENT_DAYS = 14;

/** Renew one ended action (I-04.28), with its toast. `renewAction`: the canvas context's; `onRenewed` after success. */
export function RenewButton({ action, renewAction, onRenewed, ...props }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const renew = () => renewAction(profile._id, action._id, profile.token, () => {
    toast.success(t('ended.renewed', { summary: action.summary }));
    onRenewed?.();
  }, (error) => toast.error(error, t('ended.failed')));
  return (
    <Button variant="secondary" size="sm" onClick={renew} aria-label={t('ended.renew_named', { summary: action.summary })} {...props}>
      {t('ended.renew')}
    </Button>
  );
}

/** Repeating actions of open goals (or of no goal) that ended in the last RECENT_DAYS days, latest first. */
export function recentlyEnded(actions, goals, today = new Date()) {
  const open = new Set(goals.filter((goal) => !goal.achieved).map((goal) => goal._id));
  return actions
    .filter((action) => (!action.goal_id || open.has(action.goal_id)) && endedOn(action, today)
      && differenceInCalendarDays(today, endedOn(action, today)) <= RECENT_DAYS)
    .sort((a, b) => endedOn(b, today) - endedOn(a, today));
}

/** "Ended recently" on Today: a habit whose end date has passed says so instead of disappearing. */
export default function EndedActions({ actions, goals, renewAction, onRenewed }) {
  const { t } = useTranslation('canvas');
  const ended = renewAction ? recentlyEnded(actions, goals) : [];
  if (!ended.length) return null;
  return (
    <section aria-labelledby="today-ended-title">
      <h2 id="today-ended-title" className="h5">{t('ended.title')}</h2>
      <ul className={styles.list}>
        {ended.map((action) => (
          <li key={action._id} className={styles.item}>
            <span className={styles.summary}>
              {action.summary}
              <small className="d-block text-muted">{t('ended.on', { date: formatDisplayDate(action.end_date) })}</small>
            </span>
            <RenewButton action={action} renewAction={renewAction} onRenewed={onRenewed} />
          </li>
        ))}
      </ul>
    </section>
  );
}
