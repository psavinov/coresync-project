import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../../context/AuthContext';
import { FLAGS, useFlag } from '../../context/useFlag';
import { useEntitlement } from '../../context/useEntitlement';
import { consentAPICall } from '../../util/api/user.api';
import UpgradePrompt from '../common/UpgradePrompt';

/**
 * Settings › AI suggestions (I-16.05, plans/16 §16.2/§16.4). Off by default; saved at once as a consent record
 * (kind `ai_suggestions`), so turning it off is one click and also forgets cached drafts. The help text says what
 * data is used and what isn't.
 */
export default function AiSettings() {
  const { t } = useTranslation('settings');
  const { profile, setProfile } = useAuth();
  const paused = useFlag(FLAGS.AI_KILL_SWITCH, false) === true;
  const perDay = useEntitlement('ai.requests_per_day');
  const [state, setState] = useState({ saving: false, error: null, saved: false });
  if (!profile) return null;

  const onChange = (event) => {
    const granted = event.target.checked;
    setState({ saving: true, error: null, saved: false });
    consentAPICall(profile._id, profile.token, 'ai_suggestions', granted, 'settings', () => {
      setProfile({ ...profile, ai_opt_in: granted });
      setState({ saving: false, error: null, saved: true });
    }, (error) => setState({
      saving: false, saved: false, error: error?.message || t('privacy.save_failed'),
    }));
  };

  return (
    <div className="mb-3">
      <Form.Check
        type="switch"
        id="ai-opt-in-switch"
        className="mt-3"
        checked={!!profile.ai_opt_in}
        disabled={state.saving}
        onChange={onChange}
        label={t('privacy.ai_opt_in')}
        aria-describedby="aiOptInHelp"
      />
      <Form.Text className="fw-light helper-text" id="aiOptInHelp" muted>
        {t('privacy.ai_opt_in_help')}
      </Form.Text>
      {perDay === 0 && <UpgradePrompt feature="ai.requests_per_day" limit={0} className="mt-2" />}
      {paused && <p className="small text-body-secondary mt-2 mb-0">{t('privacy.ai_paused')}</p>}
      {state.error && <Alert variant="danger" className="mt-2 mb-0">{state.error}</Alert>}
      {state.saved && <div role="status" className="mt-2 small text-success">{t('privacy.saved')}</div>}
    </div>
  );
}
