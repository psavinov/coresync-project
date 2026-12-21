import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { trackEvent } from '../../analytics/client';
import { useAuth } from '../../context/AuthContext';
import { useEntitlement } from '../../context/useEntitlement';
import { FLAGS, useFlag } from '../../context/useFlag';
import { useToast } from '../feedback/FeedbackProvider';
import {
  dismissAiDraftAPICall, getReflectionAPICall, getRescheduleAPICall, getSlipRiskAPICall,
} from '../../util/api/ai.api';
import { updateActionAPICall } from '../../util/api/action.api';
import { versionTag } from '../../util/api/client';
import { atTime, toApiDateTime, toDate } from '../../util/dates';
import AiResult from './AiResult';
import { useAiAvailable, useAiShown } from './useAiAvailable';

const LAST_MINUTE = 23 * 60 + 59;
const pad = (n) => String(n).padStart(2, '0');
const minutesOf = (date) => date.getHours() * 60 + date.getMinutes();

/**
 * The PATCH body that moves an action to `time` ("HH:mm") on the same days (I-16.13): the start keeps its date, the
 * end (a repeating action's last day, or a one-off's end) keeps its date and the same length, capped at 23:59.
 */
export function movedTimes(action, time) {
  const start = toDate(action.start_date);
  const moved = atTime(start, time);
  const body = { start_date: toApiDateTime(moved) };
  const end = toDate(action.end_date);
  if (end) {
    const length = Math.max(0, minutesOf(end) - minutesOf(start));
    const endAt = Math.min(minutesOf(moved) + length, LAST_MINUTE);
    body.end_date = toApiDateTime(atTime(end, `${pad(Math.floor(endAt / 60))}:${pad(endAt % 60)}`));
  }
  return body;
}

/** Whether to offer coaching on Today: AI available (opt-in, no kill switch, quota), plan feature and rollout flag. */
export function useCoachingAvailable() {
  const ai = useAiAvailable();
  const plan = useEntitlement('ai.coaching');
  const flag = useFlag(FLAGS.AI_COACHING, true);
  return ai && plan !== false && flag !== false;
}

// at-risk actions first (I-16.14), then one question (I-16.15), then better times (I-16.13)
const USE_CASES = ['slip_risk', 'reflection_prompt', 'reschedule'];
const FETCH = { slip_risk: getSlipRiskAPICall, reflection_prompt: getReflectionAPICall, reschedule: getRescheduleAPICall };
const HEADINGS = { slip_risk: 'coach.at_risk', reflection_prompt: 'coach.question' };
const itemsOf = (result) => (result?.kind === 'draft' ? result.output?.items || [] : []);

/**
 * "Coach" on Today: AI drafts from the user's own check-ins, labelled "AI suggestion", one block per use case.
 * * `slip_risk` (I-16.14): actions likely to be missed this week, with one remedy each: a better time (one tap), or
 *   pausing / a smaller version (both open the goal, where the user decides);
 * * `reflection_prompt` (I-16.15): one question about what keeps getting in the way of an action (from the reasons
 *   given after skips) with one remedy: a better time (one tap), the goal (a smaller step, another day, a reminder)
 *   or the value it serves;
 * * `reschedule` (I-16.13): a better time (one tap: the action's times change, If-Match) or weekday (opens the goal:
 *   moving a weekly action's day is the user's call in the editor).
 * An action is shown once: at risk, else in the question, else as a better time.
 * "Not now" hides a draft for 4 weeks (Undo brings it back). Renders nothing without drafts.
 */
export default function TodayCoach() {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const on = useCoachingAvailable();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [results, setResults] = useState({});

  useEffect(() => {
    setResults({});
    if (!on || !userId) return undefined;
    let alive = true;
    USE_CASES.forEach((useCase) => FETCH[useCase](userId, tokenRef.current,
      (data) => { if (alive && data?.kind) setResults((prev) => ({ ...prev, [useCase]: data })); },
      () => {}));
    return () => { alive = false; };
  }, [on, userId]);

  const seen = new Set();
  const shown = {};
  USE_CASES.forEach((useCase) => {
    shown[useCase] = itemsOf(results[useCase]).filter((item) => !seen.has(item.action_id));
    shown[useCase].forEach((item) => seen.add(item.action_id));
  });
  useAiShown(shown.slip_risk.length ? results.slip_risk : null, 'slip_risk');
  useAiShown(shown.reflection_prompt.length ? results.reflection_prompt : null, 'reflection_prompt');
  useAiShown(shown.reschedule.length ? results.reschedule : null, 'reschedule');

  const edit = useCallback((useCase, change) => setResults((prev) => (prev[useCase] ? {
    ...prev, [useCase]: { ...prev[useCase], output: { ...prev[useCase].output, items: change(prev[useCase].output.items) } },
  } : prev)), []);
  const drop = (useCase, item) => edit(useCase, (items) => items.filter((x) => x !== item));
  const putBack = (useCase, item) => edit(useCase, (items) => [...items, item]);

  const blocks = USE_CASES.filter((useCase) => results[useCase]
    && (results[useCase].kind !== 'draft' || shown[useCase].length));
  if (!blocks.length) return null;

  const apply = (useCase, item) => {
    const action = results[useCase].actions?.[item.action_id];
    if (!action) return;
    drop(useCase, item);
    updateActionAPICall(userId, item.action_id, tokenRef.current, movedTimes(action, item.to_time), () => {
      trackEvent('ai_draft_accepted', { use_case: useCase, edited: false });
      toast.success(t('coach.moved', { summary: action.summary, time: item.to_time }));
    }, (error) => { putBack(useCase, item); toast.error(error, t('coach.move_failed')); }, { ifMatch: versionTag(action) });
  };

  const notNow = (useCase, item) => {
    drop(useCase, item);
    trackEvent('ai_draft_dismissed', { use_case: useCase });
    dismissAiDraftAPICall(userId, useCase, item.action_id, tokenRef.current, () => {
      toast.undoable(t('coach.hidden'), (done, fail) => dismissAiDraftAPICall(userId, useCase, item.action_id,
        tokenRef.current, () => { putBack(useCase, item); done(); }, fail, { restore: true }));
    }, (error) => { putBack(useCase, item); toast.error(error, t('coach.move_failed')); });
  };

  const buttons = (useCase, item, action) => {
    const name = action.summary || '';
    const moveTo = item.to_time && (item.kind === 'time' || item.remedy === 'time') && action.start_date;
    const goalLabel = {
      weekday: ['coach.change_day', 'coach.change_day_named'],
      reminder: ['coach.set_reminder', 'coach.set_reminder_named'],
    }[item.kind === 'weekday' ? 'weekday' : item.remedy] || ['coach.open_goal', 'coach.open_goal_named'];
    const toGoal = action.goal_id && (item.kind === 'weekday' || ['pause', 'smaller', 'goal', 'reminder'].includes(item.remedy));
    const toValue = item.remedy === 'value' && item.value_id;
    return (
      <div className="d-flex flex-wrap gap-2">
        {moveTo && (
          <Button size="sm" variant="primary" onClick={() => apply(useCase, item)}
            aria-label={t('coach.move_named', { summary: name, time: item.to_time })}>
            {t('coach.move_to', { time: item.to_time })}
          </Button>
        )}
        {toGoal && (
          <Link className="btn btn-sm btn-secondary" to={`/app/goals/${action.goal_id}`}
            aria-label={t(goalLabel[1], { summary: name })}>
            {t(goalLabel[0])}
          </Link>
        )}
        {toValue && (
          <Link className="btn btn-sm btn-secondary" to={`/app/values/${item.value_id}`}
            aria-label={t('coach.open_value_named', { summary: name })}>
            {t('coach.open_value')}
          </Link>
        )}
        <Button size="sm" variant="ghost" onClick={() => notNow(useCase, item)}
          aria-label={t('coach.not_now_named', { summary: name })}>
          {t('coach.not_now')}
        </Button>
      </div>
    );
  };

  return (
    <section aria-labelledby="today-coach-title" className="mb-3">
      <h2 id="today-coach-title" className="h5">{t('coach.title')}</h2>
      {blocks.map((useCase) => (
        <AiResult key={useCase} className="mb-2" result={{ ...results[useCase], use_case: useCase }}>
          {HEADINGS[useCase] && <h3 className="h6">{t(HEADINGS[useCase])}</h3>}
          <ul className="list-unstyled mb-0">
            {shown[useCase].map((item) => (
              <li key={`${useCase}-${item.action_id}`} className="py-1">
                <p className="mb-1">{item.text}</p>
                {buttons(useCase, item, results[useCase].actions?.[item.action_id] || {})}
              </li>
            ))}
          </ul>
        </AiResult>
      ))}
    </section>
  );
}
