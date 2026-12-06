import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import AiResult from '../components/ai/AiResult';
import { useAiAvailable, useAiShown } from '../components/ai/useAiAvailable';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { explainReportValueAPICall } from '../util/api/ai.api';
import { toUserMessage } from '../util/api/errorMessages';

/**
 * "Explain" on a report value card (I-16.08): asks for an AI draft of why the value has its status, in plain words
 * with the user's own numbers, and shows it under the card with the "AI suggestion" label. Only offered when AI is
 * available to the user (opted in, plan, kill switch); nothing in the report changes.
 */
export default function ExplainValue({ value }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const available = useAiAvailable();
  const [state, setState] = useState({ busy: false, result: null, error: null });
  useAiShown(state.result, 'report_explanation');
  if (!available || !profile) return null;

  const explain = () => {
    setState({ busy: true, result: null, error: null });
    explainReportValueAPICall(profile._id, value._id, profile.token,
      (result) => setState({ busy: false, result, error: null }),
      (error) => setState({ busy: false, result: null, error: error?.body || { message: error?.message } }));
  };

  const output = state.result?.output;
  const planError = ['LIMIT_REACHED', 'FEATURE_NOT_AVAILABLE'].includes(state.error?.code);
  return (
    <div className="mt-2">
      {!state.result && (
        <button type="button" className="btn btn-link btn-sm p-0" onClick={explain} disabled={state.busy}
          aria-label={`${t('explain.action')}: ${value.title}`}>
          {state.busy ? t('explain.busy') : t('explain.action')}
        </button>
      )}
      {state.result && (
        <AiResult result={state.result} className="mt-1">
          <div aria-live="polite">
            <p className="mb-1">{output?.text}</p>
            {output?.facts?.length > 0 && (
              <ul className="small mb-1">{output.facts.map((fact) => <li key={fact}>{fact}</li>)}</ul>
            )}
          </div>
          <button type="button" className="btn btn-link btn-sm p-0"
            onClick={() => setState({ busy: false, result: null, error: null })}>{t('explain.hide')}</button>
        </AiResult>
      )}
      {state.error && (planError
        ? <UpgradePrompt error={state.error} className="mt-1" />
        : <p role="alert" className="small text-danger mt-1 mb-0">{toUserMessage(state.error, t('explain.failed'))}</p>)}
    </div>
  );
}
