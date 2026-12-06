import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { trackEvent } from '../analytics/client';
import AiResult from '../components/ai/AiResult';
import { useAiAvailable, useAiShown } from '../components/ai/useAiAvailable';
import Icon from '../components/common/Icon';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { useAuth } from '../context/AuthContext';
import { sharpenGoalAPICall } from '../util/api/ai.api';
import { toUserMessage } from '../util/api/errorMessages';
import styles from './canvas.module.css';

/** The editor fields an AI draft fills (I-16.06), tagged with its use case for the accepted event (I-16.11). */
export function fieldsFromDraft(output, useCase = 'goal_sharpening') {
  return { title: output.title, min: output.levels.min, mid: output.levels.mid, max: output.levels.max, useCase };
}

/** True when the saved goal differs from the draft the user accepted (for the `edited` flag of ai_draft_accepted). */
export function editedSinceDraft(draftFields, saved) {
  return ['title', 'min', 'mid', 'max'].some((key) => (draftFields[key] || '').trim() !== (saved[key] || '').trim());
}

/**
 * "Improve with AI" in the goal editor (I-16.06, plans/16 §16.1 #1): turns the title typed so far into a draft with
 * minimum / target / stretch levels and up to 3 starter actions. The draft is shown, never applied by itself:
 * "Use this draft" fills the form (`onUse(fields)`), the user can still edit everything, and nothing is saved until
 * they press Save. "Dismiss" throws it away. If no AI answer comes in time, catalogue ideas are offered instead
 * (`onPickIdea(idea)`). Only offered when AI is available to the user (opt-in, plan, kill switch).
 */
export default function GoalSharpen({ valueId, title, onUse, onPickIdea }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const available = useAiAvailable();
  const [state, setState] = useState({ busy: false, result: null, error: null });
  useAiShown(state.result, 'goal_sharpening');
  if (!available || !profile || !valueId) return null;

  const reset = () => setState({ busy: false, result: null, error: null });
  const improve = () => {
    setState({ busy: true, result: null, error: null });
    sharpenGoalAPICall(profile._id, { title: title.trim(), value_id: valueId }, profile.token,
      (result) => setState({ busy: false, result, error: null }),
      (error) => setState({ busy: false, result: null, error: error?.body || { message: error?.message } }));
  };
  const use = () => {
    onUse(fieldsFromDraft(state.result.output));
    reset();
  };
  const dismiss = () => {
    trackEvent('ai_draft_dismissed', { use_case: 'goal_sharpening' });
    reset();
  };

  const { result, error } = state;
  const out = result?.kind === 'draft' ? result.output : null;
  return (
    <div className="mt-2">
      {!result && (
        <button type="button" className="btn btn-sm btn-outline-secondary" onClick={improve}
          disabled={state.busy || !title.trim()}>
          <Icon name="sparkles" className="me-1" />{state.busy ? t('sharpen.busy') : t('sharpen.action')}
        </button>
      )}
      {result && result.kind !== 'fallback' && (
        <AiResult result={result} className="border rounded p-2 mt-1">
          {out && (
            <div aria-live="polite">
              <p className="fw-semibold mb-1">{out.title}</p>
              <dl className="small mb-1">
                <dt>{t('target.min')}</dt><dd className="mb-1">{out.levels.min}</dd>
                <dt>{t('target.mid')}</dt><dd className="mb-1">{out.levels.mid}</dd>
                <dt>{t('target.max')}</dt><dd className="mb-1">{out.levels.max}</dd>
              </dl>
              {out.actions.length > 0 && (
                <>
                  <p className="small mb-1">{t('sharpen.actions')}</p>
                  <ul className="small mb-1">{out.actions.map((a) => <li key={a.summary}>{a.summary}</li>)}</ul>
                </>
              )}
              {out.note && <p className="small text-muted mb-2">{out.note}</p>}
              <div className="d-flex gap-2">
                <button type="button" className="btn btn-sm btn-primary" onClick={use}>{t('sharpen.use')}</button>
                <button type="button" className="btn btn-sm btn-link" onClick={dismiss}>{t('sharpen.dismiss')}</button>
              </div>
            </div>
          )}
        </AiResult>
      )}
      {result?.kind === 'fallback' && (
        <div className="mt-1" role="status">
          <p className="small text-muted mb-1">{t('sharpen.fallback')}</p>
          <ul className={`list-unstyled m-0 ${styles.ideaList}`}>
            {(result.items || []).map((idea) => (
              <li key={idea.id} className={styles.idea}>
                <button type="button" className={styles.ideaPick} onClick={() => { onPickIdea(idea); reset(); }}>
                  {idea.title}
                </button>
              </li>
            ))}
          </ul>
          <button type="button" className="btn btn-sm btn-link px-0" onClick={reset}>{t('sharpen.dismiss')}</button>
        </div>
      )}
      {error && (['LIMIT_REACHED', 'FEATURE_NOT_AVAILABLE'].includes(error.code)
        ? <UpgradePrompt error={error} className="mt-1" />
        : <p role="alert" className="small text-danger mt-1 mb-0">{toUserMessage(error, t('sharpen.failed'))}</p>)}
    </div>
  );
}
