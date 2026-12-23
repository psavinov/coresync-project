import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { addDays, differenceInCalendarDays, subDays } from 'date-fns';
import Button from 'react-bootstrap/Button';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { useTheme } from '../theme/ThemeContext';
import { useNotifications } from '../context/NotificationsContext';
import { valueColorVars } from '../theme/valuePalette';
import { checkInAPICall, getActionLogsAPICall, getMissedOccurrencesAPICall, undoCheckInAPICall } from '../util/api/actionLog.api';
import useOnline from '../util/useOnline';
import { useCheckInQueue } from '../util/offlineQueue';
import { getNotificationsAPICall } from '../util/api/notification.api';
import { dismissInsightAPICall, getReportV2APICall, restoreInsightAPICall } from '../util/api/report.api';
import { actionTimes, formatDisplayDate, formatIsoDay, toDate } from '../util/dates';
import { insightText } from '../report/insightText';
import { shouldPromptReview } from '../report/reviewState';
import styles from './TodayView.module.css';
import { FLAGS, useFlag } from '../context/useFlag';
import Notice from '../components/common/Notice';
import ProgressRing from '../components/progress/ProgressRing';
import Hint from '../hints/Hint';
import { useBannerSlot, useHints } from '../hints/HintsProvider';
import PageHeader from '../components/layout/PageHeader';
import FocusStrip from '../report/FocusStrip';
import TodayCoach from '../components/ai/TodayCoach';
import SkipReason from './SkipReason';
import QuickAdd from './QuickAdd';
import EndedActions from './EndedActions';
import { PausedBanner } from './PauseEverything';
import CatchUp, { CATCH_UP_DAYS, catchUpItems } from './CatchUp';

const STREAK_LOOKBACK_DAYS = 60;
const INSIGHT_QUIET_DAYS = 7;   // DS-23 (F9)
const DUE_SOON_DAYS = 14;
const SWIPE_PX = 80;
const DOT = ' \u00b7 ';
// B-066: touch screens get the swipe hint as visible text, once above the list (a `title` tooltip never shows there).
const coarsePointer = () => typeof window !== 'undefined' && !!window.matchMedia?.('(pointer: coarse)').matches;

/** Consecutive days with at least one done check-in, ending today (or yesterday, if today has none yet). */
export function streakDays(logs, today = new Date()) {
  const days = new Set(logs.filter((log) => log.status === 'done').map((log) => log.occurrence_date));
  let day = days.has(formatIsoDay(today)) ? today : subDays(today, 1);
  let streak = 0;
  while (days.has(formatIsoDay(day))) {
    streak += 1;
    day = subDays(day, 1);
  }
  return streak;
}

/** Open goals whose deadline is today or within the next 14 days, soonest first. */
export function dueSoonGoals(goals, today = new Date()) {
  const end = addDays(today, DUE_SOON_DAYS);
  return goals
    .filter((goal) => !goal.achieved && toDate(goal.deadline))
    .filter((goal) => {
      const deadline = toDate(goal.deadline);
      return differenceInCalendarDays(deadline, today) >= 0 && differenceInCalendarDays(deadline, end) <= 0;
    })
    .sort((a, b) => toDate(a.deadline) - toDate(b.deadline));
}

function DueAction({ action, goalTitle, onCheckIn }) {
  const { t } = useTranslation('canvas');
  const start = useRef(null);
  const onTouchStart = (event) => { start.current = event.touches[0].clientX; };
  const onTouchEnd = (event) => {
    if (start.current === null) return;
    const dx = event.changedTouches[0].clientX - start.current;
    start.current = null;
    if (dx > SWIPE_PX) onCheckIn(action, 'done');
    else if (dx < -SWIPE_PX) onCheckIn(action, 'skipped');
  };
  return (
    // Swiping is a touch shortcut; the Done / Skip buttons are the accessible way (and work one-handed).
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <li className={styles.item} onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      <span className={styles.summary}>
        {action.summary}
        {/* B-069: the time it's planned for, then its goal */}
        <small className="d-block text-muted">{[actionTimes(action), goalTitle].filter(Boolean).join(DOT)}</small>
      </span>
      <span className={`${styles.buttons} cs-gap`}>
        <Button variant="success" aria-label={t('today.done_named', { summary: action.summary })}
          onClick={() => onCheckIn(action, 'done')}><Icon name="checkmark" className="me-1" />{t('today.done')}</Button>
        <Button variant="ghost" aria-label={t('today.skip_named', { summary: action.summary })}
          onClick={() => onCheckIn(action, 'skipped')}>{t('today.skip')}</Button>
      </span>
    </li>
  );
}

/**
 * /app (I-04.15): what to do today. Due actions grouped by value (colour stripe) with one-tap Done / Skip (and
 * swipe on touch screens), what was missed lately ("Catch up"), today's progress and streak (updated without a reload), goals due in the next 14 days
 * and the report's top insight. With nothing due it suggests planning an action for the most important value.
 */
const TodayView = memo(function TodayView({ values, goals, actions = [], addAction, updateAction, renewAction, onAddValue }) {
  const { t } = useTranslation('canvas');
  const { t: tr } = useTranslation('report');
  const reportV2 = useFlag(FLAGS.REPORT_V2, true) !== false;      // I-14.09
  const { profile } = useAuth();
  const toast = useToast();
  const { resolved: theme } = useTheme();
  const online = useOnline();
  // I-15.12: offline check-ins are queued on the device and sent when the connection returns (was read-only, I-04.24).
  const offline = !online || !!profile?.offline;
  const [due, setDue] = useState(null);
  const [logs, setLogs] = useState([]);
  const [missed, setMissed] = useState([]);   // I-04.29
  const [insight, setInsight] = useState(null);
  const userId = profile?._id;
  const token = profile?.token;
  const tokenRef = useRef(token);
  tokenRef.current = token;
  const today = formatIsoDay(new Date());

  const load = useCallback(() => {
    if (!userId) return;
    getNotificationsAPICall(userId, tokenRef.current, (data) => setDue(Array.isArray(data) ? data : []), () => setDue([]));
    getActionLogsAPICall(userId, formatIsoDay(subDays(new Date(), STREAK_LOOKBACK_DAYS)), formatIsoDay(new Date()),
      tokenRef.current, (data) => setLogs(Array.isArray(data) ? data : []), () => setLogs([]));
    getMissedOccurrencesAPICall(userId, CATCH_UP_DAYS, tokenRef.current,
      (data) => setMissed(Array.isArray(data) ? data : []), () => setMissed([]));
  }, [userId]);

  // I-08.17: a reminder arriving now (e.g. 18:00) shows up without a reload.
  const { subscribe } = useNotifications();
  useEffect(() => subscribe((event) => {
    if (event.event === 'notification.created' && event.data?.type === 'reminder.due') {
      getNotificationsAPICall(userId, tokenRef.current, (data) => setDue(Array.isArray(data) ? data : []), () => {});
    }
  }), [subscribe, userId]);

  const { pending: queued, queue, unqueue } = useCheckInQueue(userId, token, (result) => {
    load();
    if (result.sent) toast.success(t('today.synced', { count: result.sent }));
    if (result.dropped) toast.warning(t('today.sync_dropped', { count: result.dropped }));
  });

  useEffect(() => {
    load();
    if (!userId) return;
    getReportV2APICall(userId, tokenRef.current, (data) => setInsight(data?.insights?.top?.[0] || null), () => setInsight(null));
  }, [load, userId, profile?.paused]);   // I-04.30: pausing or resuming everything changes what's due

  const queueCheckIn = useCallback((action, status, date) => {
    queue(action._id, date, status).then(() => {
      toast.undoable(t('today.queued', { summary: action.summary }), (done, fail) => unqueue(action._id, date).then(done, fail));
    }, (error) => toast.error(error, t('today.check_in_failed')));
  }, [queue, unqueue, toast, t]);

  const { done: hintDone } = useHints();
  // DS-20: the review prompt and the insight share the one non-critical banner slot (survey and install too).
  const reviewSlot = useBannerSlot('review', !!reportV2 && shouldPromptReview(userId));
  const insightSlot = useBannerSlot('insight', !!insight && insightsAllowed(profile, logs));
  const [askReason, setAskReason] = useState(null);   // { action, date }
  /** Check `action` in on `date`: today, or a day it was missed on ("Catch up", I-04.29). */
  const checkIn = useCallback((action, status, date = today) => {
    hintDone('today.swipe');
    if (offline) { queueCheckIn(action, status, date); return; }
    if (date === today) setDue((prev) => prev.filter((item) => item._id !== action._id));
    const log = { action_id: action._id, occurrence_date: date, status };
    setLogs((prev) => [...prev.filter((l) => !(l.action_id === action._id && l.occurrence_date === date)), log]);
    checkInAPICall(userId, action._id, date, status, tokenRef.current, () => {
      // I-16.15: after a skip, "What got in the way?" (optional); Undo takes it away with the skip
      if (status === 'skipped') setAskReason({ action, date });
      const undo = (done, fail) => undoCheckInAPICall(userId, action._id, date, tokenRef.current, () => {
        setAskReason((current) => (current?.action._id === action._id ? null : current));
        load(); done();
      }, fail);
      toast.undoable(t(status === 'done' ? 'today.checked_done' : 'today.checked_skipped', { summary: action.summary }), undo);
    }, (error) => {
      if (date === today) setDue((prev) => (prev.some((item) => item._id === action._id) ? prev : [...prev, action]));
      setLogs((prev) => prev.filter((l) => l !== log));
      if (error?.status === 0) { queueCheckIn(action, status, date); return; }   // the connection dropped: keep it for later
      toast.error(error, t('today.check_in_failed'));
    });
  }, [offline, queueCheckIn, userId, today, load, toast, t, hintDone]);

  // I-02.16: "I know, it's intentional" hides the insight for 30 days (Undo restores it).
  const dismissInsight = () => {
    const current = insight;
    setInsight(null);
    dismissInsightAPICall(userId, current.code, '_', tokenRef.current, () => {
      toast.undoable(t('today.insight_dismissed'), (done, fail) => restoreInsightAPICall(userId, current.code, '_',
        tokenRef.current, () => { setInsight(current); done(); }, fail));
    }, (error) => { setInsight(current); toast.error(error, t('today.check_in_failed')); });
  };

  // Queued check-ins count as done/skipped here until the server has them.
  const queuedKeys = new Set(queued.map((entry) => `${entry.actionId}:${entry.date}`));
  const shownLogs = [
    ...logs.filter((log) => !queuedKeys.has(`${log.action_id}:${log.occurrence_date}`)),
    ...queued.map((entry) => ({ action_id: entry.actionId, occurrence_date: entry.date, status: entry.status, queued: true })),
  ];
  // a missed day that has a check-in (or a queued one) by now is caught up
  const loggedKeys = new Set(shownLogs.map((log) => `${log.action_id}:${log.occurrence_date}`));
  const catchUp = catchUpItems(missed).filter((item) => !loggedKeys.has(`${item.action_id}:${item.date}`));
  const shownDue = due && due.filter((action) => !queuedKeys.has(`${action._id}:${today}`));
  const todayLogs = shownLogs.filter((log) => log.occurrence_date === today);
  const doneToday = todayLogs.filter((log) => log.status === 'done').length;
  const total = (shownDue?.length || 0) + todayLogs.length;
  const streak = streakDays(shownLogs);
  const soon = useMemo(() => dueSoonGoals(goals), [goals]);
  const goalTitle = (id) => goals.find((goal) => goal._id === id)?.title;
  const groups = values
    .map((value) => ({ value, actions: (shownDue || []).filter((action) => action.value_id === value._id) }))
    .filter((group) => group.actions.length);
  const topValue = values[0];

  return (
    <div className={styles.today}>
      <PageHeader centered title={t('common:nav.today')} purpose={t('common:page_purpose.today')} />
      <div className={styles.stats} aria-live="polite">
        {total > 0 && (
          <span className="d-inline-flex align-items-center gap-2">
            <ProgressRing done={doneToday} total={total} />
            <strong>{t('today.progress', { done: doneToday, total })}</strong>
          </span>
        )}
        <span>
          <Icon name="flag" className="me-1" />
          {streak ? t('today.streak', { count: streak }) : t('today.streak_none')}
        </span>
        {queued.length > 0 && (
          <span className="text-muted">
            <Icon name="devices" className="me-1" />
            {offline ? t('today.pending_offline', { count: queued.length }) : t('today.pending_syncing', { count: queued.length })}
          </span>
        )}
      </div>

      <PausedBanner />

      {reviewSlot && (
        <Notice variant="neutral" icon="calendar" role="complementary" aria-label={t('today.review_label')}
          actions={<Link to="/app/review" className="alert-link">{t('today.review_start')}</Link>}>
          {t('today.review_prompt')}
        </Notice>
      )}

      {insightSlot && (
        <Notice variant="info" icon="sparkles" role="complementary" aria-label={t('today.focus')}
          onDismiss={dismissInsight} dismissLabel={t('today.dismiss_insight')}
          actions={<Link to="/app/report" className="alert-link">{t('today.open_report')}</Link>}>
          {insightText(tr, insight)}
        </Notice>
      )}

      <FocusStrip />

      {/* I-16.13+: AI coaching drafts (opted-in users on a plan with ai.coaching) */}
      <TodayCoach />

      {askReason && <SkipReason key={`${askReason.action._id}:${askReason.date}`} action={askReason.action} date={askReason.date} onClose={() => setAskReason(null)} />}

      {/* I-16.16: one sentence → an action draft, reviewed in the editor */}
      <QuickAdd values={values} goals={goals} addAction={addAction} onAdded={load} />

      <section aria-labelledby="today-due-title">
        <h2 id="today-due-title" className="h5">{t('today.due')}</h2>
        {shownDue !== null && groups.length === 0 && (
          values.length ? (
            <div className="mb-3">
              <p>{t('today.nothing_due')}</p>
              <Link className="btn btn-primary" to={`/app/values/${topValue._id}`}>
                <Icon name="plus" className="me-1" />{t('today.plan_for', { title: topValue.title })}
              </Link>
            </div>
          ) : (
            <div className="mb-3">
              <p>{t('today.no_values')}</p>
              <Button variant="primary" onClick={onAddValue}><Icon name="plus" className="me-1" />{t('today.add_value')}</Button>
            </div>
          )
        )}
        {/* DS-20: the swipe explanation is a tip now (touch screens, until the first check-in); B-066's text moved there. */}
        <Hint id="today.swipe" when={groups.length > 0 && coarsePointer()} />
        {/* DS-22 (F19): skipping is fine; said once, before the first check-in ever, in place of a tip. */}
        {groups.length > 0 && logs.length === 0 && <p className="small text-muted mb-2">{t('today.skip_ok')}</p>}
        {groups.map(({ value, actions }) => (
          <div key={value._id} className={styles.group} style={valueColorVars(value.color, theme)}>
            <h3 className={styles.groupTitle}>{value.title}</h3>
            <ul className={styles.list}>
              {actions.map((action) => (
                <DueAction key={action._id} action={action} goalTitle={goalTitle(action.goal_id)} onCheckIn={checkIn} />
              ))}
            </ul>
          </div>
        ))}
      </section>

      <CatchUp items={catchUp} goalTitle={goalTitle} updateAction={updateAction} onMoved={load}
        onCheckIn={(item, status) => checkIn({ _id: item.action_id, summary: item.summary }, status, item.date)} />

      <EndedActions actions={actions} goals={goals} renewAction={renewAction} onRenewed={load} />

      {soon.length > 0 && (
        <section aria-labelledby="today-soon-title">
          <h2 id="today-soon-title" className="h5">{t('today.due_soon')}</h2>
          <ul className="list-unstyled">
            {soon.map((goal) => (
              <li key={goal._id} className="py-1">
                <Link to={`/app/goals/${goal._id}`}>{goal.title}</Link>{' '}
                <small className="text-muted">{t('today.due_on', { date: formatDisplayDate(goal.deadline) })}</small>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
});

/**
 * DS-23 (F9): no insight before the first check-in or in the first 7 days after onboarding: a new user hasn't
 * done anything yet for the report to comment on.
 */
export function insightsAllowed(profile, logs, now = new Date()) {
  if (!logs?.length) return false;
  const finished = profile?.onboarding?.finished_at;
  return !finished || differenceInCalendarDays(now, new Date(finished)) >= INSIGHT_QUIET_DAYS;
}

export default TodayView;
