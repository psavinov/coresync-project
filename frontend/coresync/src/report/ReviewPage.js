import { memo, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import MicroSurvey from '../components/survey/MicroSurvey';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { checkInAPICall, getMissedOccurrencesAPICall } from '../util/api/actionLog.api';
import { createReportSnapshotAPICall } from '../util/api/report.api';
import { formatDisplayDate, toDate } from '../util/dates';
import { loadReview as load, reviewKey } from './reviewState';
import styles from './ReportPage.module.css';
import PageHeader from '../components/layout/PageHeader';
import { useFocusGoals } from './FocusStrip';


export { reviewKey };

export const STEPS = ['overdue', 'missed', 'focus'];
export const FOCUS_MAX = 3;
const MISSED_DAYS = 7;

/** Open goals whose deadline is before today. */
export function overdueGoals(goals, today = new Date()) {
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return goals.filter((goal) => !goal.achieved && goal.deadline && toDate(goal.deadline) < start);
}

/**
 * /app/review (I-02.22): a five-minute weekly review in three steps — overdue goals (mark achieved, move the
 * deadline or keep), missed actions of the last 7 days (done / skip, or skip all), then up to 3 goals to focus on
 * next week. Every step can be skipped; progress is kept per week in localStorage, so the review resumes where it
 * was left. Finishing saves a `review` snapshot with the focus goals. The stepper is an ordered list with
 * `aria-current="step"`, and focus moves to each step's heading.
 */
const ReviewPage = memo(function ReviewPage({ goals = [], values = [], updateGoal }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const toast = useToast();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const key = reviewKey(userId);
  const [state, setState] = useState(() => ({ step: 0, kept: [], focus: [], finished: false, ...load(key) }));
  const [missed, setMissed] = useState(null);
  const lastFocus = useFocusGoals();                 // RP-05: last week's picks start the focus step
  const [prefilled, setPrefilled] = useState(false);
  useEffect(() => {
    if (prefilled || state.finished || state.focus.length || !lastFocus.length) return;
    const ids = lastFocus.filter((goal) => !goal.achieved).map((goal) => goal._id).slice(0, FOCUS_MAX);
    if (ids.length) { setState((s) => ({ ...s, focus: ids })); setPrefilled(true); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastFocus]);
  const [saving, setSaving] = useState(false);
  const headingRef = useRef(null);
  const firstRender = useRef(true);

  useEffect(() => { localStorage.setItem(key, JSON.stringify(state)); }, [key, state]);
  useEffect(() => {
    if (firstRender.current) { firstRender.current = false; return; }
    headingRef.current?.focus();
  }, [state.step, state.finished]);
  useEffect(() => {
    if (!userId) return;
    getMissedOccurrencesAPICall(userId, MISSED_DAYS, tokenRef.current, (list) => setMissed(Array.isArray(list) ? list : []),
      () => setMissed([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  const update = (patch) => setState((prev) => ({ ...prev, ...patch }));
  const go = (step) => update({ step: Math.max(0, Math.min(STEPS.length - 1, step)) });
  const overdue = overdueGoals(goals).filter((goal) => !state.kept.includes(goal._id));
  const open = goals.filter((goal) => !goal.achieved);
  const valueTitle = (id) => values.find((value) => value._id === id)?.title;

  const achieve = (goal) => updateGoal(userId, goal._id, { achieved: true }, tokenRef.current,
    () => toast.success(t('checklist.achieved', { title: goal.title })), (err) => toast.error(err, t('checklist.achieve_failed')));

  const checkIn = (items, status) => {
    items.forEach((item) => {
      checkInAPICall(userId, item.action_id, item.date, status, tokenRef.current,
        () => setMissed((prev) => prev.filter((m) => !(m.action_id === item.action_id && m.date === item.date))),
        (err) => toast.error(err, t('review.check_in_failed')));
    });
  };

  const toggleFocus = (id) => update({
    focus: state.focus.includes(id) ? state.focus.filter((f) => f !== id) : [...state.focus, id].slice(0, FOCUS_MAX),
  });

  const finish = () => {
    setSaving(true);
    createReportSnapshotAPICall(userId, { trigger: 'review', focus_goal_ids: state.focus.filter((id) => open.some((g) => g._id === id)) },
      tokenRef.current, (saved) => { setSaving(false); update({ finished: true, reportId: saved?.id || null }); },
      (err) => { setSaving(false); toast.error(err, t('review.finish_failed')); });
  };

  const restart = () => setState({ step: 0, kept: [], focus: [], finished: false });
  const header = (
    <PageHeader className={`${styles.wide} px-0`} title={t('common:nav.review')} purpose={t('common:page_purpose.review')}
      back={{ to: '/app/report', label: t('common:nav.report') }} />
  );

  if (state.finished) {
    return (
      <div className={styles.page}>
        {header}
        <section className={`${styles.card} ${styles.wide}`} aria-labelledby="review-done">
          <h2 id="review-done" className={styles.cardTitle} tabIndex={-1} ref={headingRef}>
            <Icon name="check" className="me-1 text-success" />{t('review.done_title')}
          </h2>
          <p>{t('review.done_body')}</p>
          {state.focus.length > 0 && (
            <ul className={styles.plainList}>
              {state.focus.map((id) => goals.find((g) => g._id === id)).filter(Boolean).map((goal) => (
                <li key={goal._id}><Link to={`/app/goals/${goal._id}`}>{goal.title}</Link></li>
              ))}
            </ul>
          )}
          <div className="d-flex flex-wrap gap-2 mt-2">
            <Link className="btn btn-primary btn-sm"
              to={state.reportId ? { pathname: `/app/report/${state.reportId}`, state: { from: 'review' } } : '/app/report'}>
              {t('review.open_report')}</Link>
            <button type="button" className="btn btn-ghost btn-sm" onClick={restart}>{t('review.again')}</button>
          </div>
          <MicroSurvey context="weekly_review" />
        </section>
      </div>
    );
  }

  const step = STEPS[state.step];
  return (
    <div className={styles.page}>
      {header}
      <section className={`${styles.card} ${styles.wide}`} aria-labelledby="review-step">
        <nav aria-label={t('review.steps')}>
          <ol className={styles.stepper}>
            {STEPS.map((name, index) => (
              <li key={name} className={`${styles.stepperItem} ${index === state.step ? styles.stepperCurrent : ''}`}
                aria-current={index === state.step ? 'step' : undefined}>
                <button type="button" className="btn btn-link btn-sm p-0" onClick={() => go(index)}>
                  {t('review.step_n', { n: index + 1, total: STEPS.length })}: {t(`review.${name}.title`)}
                </button>
              </li>
            ))}
          </ol>
        </nav>

        <h2 id="review-step" className={styles.cardTitle} tabIndex={-1} ref={headingRef}>{t(`review.${step}.title`)}</h2>
        <p className={styles.help}>{t(`review.${step}.intro`, { days: MISSED_DAYS, max: FOCUS_MAX })}</p>

        {step === 'overdue' && (overdue.length ? (
          <ul className={styles.checklist}>
            {overdue.map((goal) => (
              <li key={goal._id} className={styles.step}>
                <span className={styles.stepText}>
                  <Link to={`/app/goals/${goal._id}`}>{goal.title}</Link>: {t('review.overdue.since', { date: formatDisplayDate(goal.deadline) })}
                </span>
                <span className={`${styles.stepButtons} cs-gap`}>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => achieve(goal)}
                    aria-label={`${t('checklist.achieve')}: ${goal.title}`}>{t('checklist.achieve')}</button>
                  <Link className="btn btn-ghost btn-sm" to={`/app/goals/${goal._id}?edit=deadline`}
                    aria-label={`${t('cta.update_deadline')}: ${goal.title}`}>{t('cta.update_deadline')}</Link>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => update({ kept: [...state.kept, goal._id] })}
                    aria-label={`${t('review.overdue.keep')}: ${goal.title}`}>{t('review.overdue.keep')}</button>
                </span>
              </li>
            ))}
          </ul>
        ) : <p>{t('review.overdue.none')}</p>)}

        {step === 'missed' && (missed === null ? <p role="status">{t('loading')}</p> : missed.length ? (
          <>
            <ul className={styles.checklist}>
              {missed.map((item) => (
                <li key={`${item.action_id}-${item.date}`} className={styles.step}>
                  <span className={styles.stepText}>{t('review.missed.item', { summary: item.summary, date: formatDisplayDate(item.date) })}</span>
                  <span className={`${styles.stepButtons} cs-gap`}>
                    <button type="button" className="btn btn-success btn-sm" onClick={() => checkIn([item], 'done')}
                      aria-label={t('review.missed.done_named', { summary: item.summary, date: formatDisplayDate(item.date) })}>{t('review.missed.done')}</button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => checkIn([item], 'skipped')}
                      aria-label={t('review.missed.skip_named', { summary: item.summary, date: formatDisplayDate(item.date) })}>{t('review.missed.skip')}</button>
                  </span>
                </li>
              ))}
            </ul>
            <button type="button" className="btn btn-ghost btn-sm mt-2" onClick={() => checkIn(missed, 'skipped')}>
              {t('review.missed.skip_all', { count: missed.length })}
            </button>
          </>
        ) : <p>{t('review.missed.none')}</p>)}

        {step === 'focus' && (open.length ? (
          <fieldset>
            <legend className={styles.metricName}>{t('review.focus.legend', { count: state.focus.length, max: FOCUS_MAX })}</legend>
            {prefilled && <p className={styles.help}>{t('review.focus.last_week')}</p>}
            {open.map((goal) => {
              const checked = state.focus.includes(goal._id);
              return (
                <div key={goal._id} className="form-check">
                  <input type="checkbox" className="form-check-input" id={`focus-${goal._id}`} checked={checked}
                    disabled={!checked && state.focus.length >= FOCUS_MAX} onChange={() => toggleFocus(goal._id)} />
                  <label className="form-check-label" htmlFor={`focus-${goal._id}`}>
                    {goal.title}{valueTitle(goal.value_id) ? ` · ${valueTitle(goal.value_id)}` : ''}
                  </label>
                </div>
              );
            })}
          </fieldset>
        ) : <p>{t('review.focus.none')}</p>)}

        <div className="d-flex flex-wrap gap-2 mt-3">
          {state.step > 0 && <button type="button" className="btn btn-ghost btn-sm" onClick={() => go(state.step - 1)}>{t('review.back')}</button>}
          {state.step < STEPS.length - 1 ? (
            <button type="button" className="btn btn-primary btn-sm" onClick={() => go(state.step + 1)}>{t('review.next')}</button>
          ) : (
            <button type="button" className="btn btn-primary btn-sm" onClick={finish} disabled={saving}>{t('review.finish')}</button>
          )}
        </div>
      </section>
    </div>
  );
});

export default ReviewPage;
