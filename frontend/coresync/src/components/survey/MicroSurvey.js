import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { getSurveyAPICall, postSurveyAPICall } from '../../util/api/survey.api';
import Notice from '../common/Notice';
import { useBannerSlot } from '../../hints/HintsProvider';

export const SCALES = { nps: [0, 10], csat: [1, 5] };
const THANKS_MS = 4000;

/**
 * NPS / CSAT micro-survey (I-14.13). Asks the backend whether a survey is due in `context` ('app' → NPS after 30
 * days of use, 'weekly_review' → CSAT after a finished review); the backend allows one per quarter. Showing it
 * takes the slot, so it never comes back after a reload. One tap answers; "Not now" dismisses. Failures are silent.
 */
export default function MicroSurvey({ context }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [survey, setSurvey] = useState(null);     // {survey, trigger}
  const [state, setState] = useState('hidden');   // hidden · open · thanks
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!userId) return undefined;
    let live = true;
    getSurveyAPICall(userId, context, tokenRef.current, (due) => {
      if (!live || !due?.survey) return;
      const slot = { survey: due.survey, trigger: due.trigger };
      postSurveyAPICall(userId, { ...slot, action: 'shown' }, tokenRef.current, () => {
        if (live) { setSurvey(slot); setState('open'); }
      }, () => {});
    }, () => {});
    return () => { live = false; };
  }, [userId, context]);

  useEffect(() => {
    if (state !== 'thanks') return undefined;
    const timer = setTimeout(() => setState('hidden'), THANKS_MS);
    return () => clearTimeout(timer);
  }, [state]);

  // DS-20: the survey has the first claim on the shared banner slot (its "thanks" keeps it until it closes).
  const granted = useBannerSlot('survey', state !== 'hidden' && !!survey);
  if (!granted) return null;
  const send = (action, score) => {
    setSending(true);
    postSurveyAPICall(userId, { ...survey, action, ...(score === undefined ? {} : { score }) }, tokenRef.current,
      () => { setSending(false); setState(action === 'answered' ? 'thanks' : 'hidden'); },
      () => { setSending(false); setState('hidden'); });
  };

  if (state === 'thanks') {
    return <Notice variant="success" banner>{t('survey.thanks')}</Notice>;
  }
  const [min, max] = SCALES[survey.survey];
  const scores = Array.from({ length: max - min + 1 }, (_, i) => min + i);
  const questionId = `survey-${survey.survey}-question`;
  return (
    <Notice variant="neutral" banner icon="help" role="region" aria-labelledby={questionId}>
      <p id={questionId} className="mb-2 fw-semibold">{t(`survey.${survey.survey}.question`)}</p>
      <div className="d-flex flex-wrap gap-1" role="group" aria-labelledby={questionId}>
        {scores.map((score) => (
          <button key={score} type="button" className="btn btn-secondary btn-sm" disabled={sending}
            aria-label={t('survey.score_label', { score, max })} onClick={() => send('answered', score)}>{score}</button>
        ))}
      </div>
      <div className="d-flex justify-content-between small text-body-secondary mt-1" aria-hidden="true">
        <span>{t(`survey.${survey.survey}.low`)}</span><span>{t(`survey.${survey.survey}.high`)}</span>
      </div>
      <button type="button" className="btn btn-link btn-sm px-0 mt-1" disabled={sending} onClick={() => send('dismissed')}>
        {t('survey.not_now')}
      </button>
    </Notice>
  );
}
