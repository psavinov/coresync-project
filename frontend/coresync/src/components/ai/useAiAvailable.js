import { useEffect, useRef } from 'react';
import { trackEvent } from '../../analytics/client';
import { useAuth } from '../../context/AuthContext';
import { FLAGS, useFlag } from '../../context/useFlag';
import { useEntitlement } from '../../context/useEntitlement';

/**
 * Whether to offer AI actions (I-16.05): the user opted in, the kill switch is off and the plan has AI drafts
 * (an unknown entitlement counts as yes; the backend enforces anyway).
 */
export function useAiAvailable() {
  const optedIn = useAuth()?.profile?.ai_opt_in === true;
  const killed = useFlag(FLAGS.AI_KILL_SWITCH, false) === true;
  const perDay = useEntitlement('ai.requests_per_day');
  return optedIn && !killed && perDay !== 0;
}

/** Sends `ai_draft_shown` once per draft (I-16.11): `result` is an API answer; only `kind: "draft"` counts. */
export function useAiShown(result, useCase) {
  const sent = useRef(null);
  useEffect(() => {
    if (result?.kind !== 'draft' || sent.current === result) return;
    sent.current = result;
    trackEvent('ai_draft_shown', { use_case: useCase });
  }, [result, useCase]);
}
