import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { trackEvent } from '../../analytics/client';
import { useAuth } from '../../context/AuthContext';
import { useEntitlement } from '../../context/useEntitlement';
import { FLAGS, useFlag } from '../../context/useFlag';
import { useToast } from '../feedback/FeedbackProvider';
import { dismissAiDraftAPICall, getRescheduleAPICall } from '../../util/api/ai.api';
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

/**
 * "Coach" on Today (I-16.13): AI drafts from the user's own check-ins, labelled "AI suggestion". A better time is
 * applied with one tap (the action's times change, If-Match); a better weekday links to the goal so the user changes
 * it in the editor. "Not now" hides a draft for 4 weeks (Undo brings it back). Renders nothing without drafts.
 */
export default function TodayCoach() {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const on = useCoachingAvailable();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!on || !userId) { setResult(null); return undefined; }
    let alive = true;
    getRescheduleAPICall(userId, tokenRef.current, (data) => { if (alive) setResult(data?.kind ? data : null); },
      () => { if (alive) setResult(null); });
    return () => { alive = false; };
  }, [on, userId]);

  const items = result?.kind === 'draft' ? result.output?.items || [] : [];
  useAiShown(items.length ? result : null, 'reschedule');

  const drop = useCallback((item) => setResult((prev) => prev && ({
    ...prev, output: { ...prev.output, items: prev.output.items.filter((x) => x !== item) },
  })), []);
  const putBack = useCallback((item) => setResult((prev) => prev && ({
    ...prev, output: { ...prev.output, items: [...prev.output.items, item] },
  })), []);

  if (!result) return null;
  if (result.kind === 'draft' && !items.length) return null;

  const apply = (item) => {
    const action = result.actions?.[item.action_id];
    if (!action) return;
    drop(item);
    updateActionAPICall(userId, item.action_id, tokenRef.current, movedTimes(action, item.to_time), () => {
      trackEvent('ai_draft_accepted', { use_case: 'reschedule', edited: false });
      toast.success(t('coach.moved', { summary: action.summary, time: item.to_time }));
    }, (error) => { putBack(item); toast.error(error, t('coach.move_failed')); }, { ifMatch: versionTag(action) });
  };

  const notNow = (item) => {
    drop(item);
    trackEvent('ai_draft_dismissed', { use_case: 'reschedule' });
    dismissAiDraftAPICall(userId, 'reschedule', item.action_id, tokenRef.current, () => {
      toast.undoable(t('coach.hidden'), (done, fail) => dismissAiDraftAPICall(userId, 'reschedule', item.action_id,
        tokenRef.current, () => { putBack(item); done(); }, fail, { restore: true }));
    }, (error) => { putBack(item); toast.error(error, t('coach.move_failed')); });
  };

  return (
    <section aria-labelledby="today-coach-title" className="mb-3">
      <h2 id="today-coach-title" className="h5">{t('coach.title')}</h2>
      <AiResult result={{ ...result, use_case: 'reschedule' }}>
        <ul className="list-unstyled mb-0">
          {items.map((item) => {
            const action = result.actions?.[item.action_id] || {};
            const name = action.summary || '';
            return (
              <li key={`${item.action_id}-${item.kind}`} className="py-1">
                <p className="mb-1">{item.text}</p>
                <div className="d-flex flex-wrap gap-2">
                  {item.kind === 'time' && action.start_date && (
                    <Button size="sm" variant="primary" onClick={() => apply(item)}
                      aria-label={t('coach.move_named', { summary: name, time: item.to_time })}>
                      {t('coach.move_to', { time: item.to_time })}
                    </Button>
                  )}
                  {item.kind === 'weekday' && action.goal_id && (
                    <Link className="btn btn-sm btn-secondary" to={`/app/goals/${action.goal_id}`}>
                      {t('coach.change_day')}
                    </Link>
                  )}
                  <Button size="sm" variant="ghost" onClick={() => notNow(item)}
                    aria-label={t('coach.not_now_named', { summary: name })}>
                    {t('coach.not_now')}
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      </AiResult>
    </section>
  );
}
