import { useTranslation } from 'react-i18next';
import { addDays, subDays } from 'date-fns';
import Button from 'react-bootstrap/Button';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { atTime, formatDisplayDate, formatIsoDay, timeOf, toApiDateTime } from '../util/dates';
import styles from './TodayView.module.css';

export const CATCH_UP_DAYS = 7;
const MOVE_TO = ['today', 'tomorrow'];
const DOT = ' \u00b7 ';

/** From the missed occurrences: yesterday's repeats and every one-off of the last CATCH_UP_DAYS days, latest first. */
export function catchUpItems(missed, today = new Date()) {
  const yesterday = formatIsoDay(subDays(today, 1));
  return missed.filter((item) => !item.repeat || item.date === yesterday).sort((a, b) => b.date.localeCompare(a.date));
}

/**
 * "Catch up" on Today (I-04.29): what was due and has no check-in yet. Done / Skip record it on its own day; a one-off
 * can move to today or tomorrow instead (same time and length). The weekly review still handles older repeats.
 */
export default function CatchUp({ items, goalTitle, onCheckIn, updateAction, onMoved }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  if (!items.length) return null;
  const yesterday = formatIsoDay(subDays(new Date(), 1));

  const move = (item, day) => {
    const date = day === 'today' ? new Date() : addDays(new Date(), 1);
    updateAction(profile._id, item.action_id, {
      start_date: toApiDateTime(atTime(date, timeOf(item.start_date))), end_date: null, duration_minutes: item.duration_minutes ?? null,
    }, profile.token, () => {
      toast.success(t(day === 'today' ? 'catch_up.moved_today' : 'catch_up.moved_tomorrow', { summary: item.summary }));
      onMoved();
    }, (error) => toast.error(error, t('catch_up.move_failed')));
  };

  return (
    <section aria-labelledby="today-catch-up-title">
      <h2 id="today-catch-up-title" className="h5">{t('catch_up.title')}</h2>
      <p className="small text-muted mb-2">{t('catch_up.help')}</p>
      <ul className={styles.list}>
        {items.map((item) => {
          const date = formatDisplayDate(item.date);
          const named = { summary: item.summary, date };
          return (
            <li key={`${item.action_id}:${item.date}`} className={styles.item}>
              <span className={styles.summary}>
                {item.summary}
                <small className="d-block text-muted">
                  {[item.date === yesterday ? t('catch_up.yesterday') : date, goalTitle(item.goal_id)].filter(Boolean).join(DOT)}
                </small>
                {!item.repeat && updateAction && (
                  <span className="d-flex flex-wrap gap-3">
                    {MOVE_TO.map((day) => (
                      <Button key={day} size="sm" variant="link" className="p-0" onClick={() => move(item, day)}
                        aria-label={`${t(`catch_up.move_${day}`)}: ${item.summary}`}>
                        {t(`catch_up.move_${day}`)}
                      </Button>
                    ))}
                  </span>
                )}
              </span>
              <span className={`${styles.buttons} cs-gap`}>
                <Button variant="secondary" aria-label={t('catch_up.done_named', named)} onClick={() => onCheckIn(item, 'done')}>
                  <Icon name="checkmark" className="me-1" />{t('today.done')}
                </Button>
                <Button variant="ghost" aria-label={t('catch_up.skip_named', named)} onClick={() => onCheckIn(item, 'skipped')}>
                  {t('today.skip')}
                </Button>
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
