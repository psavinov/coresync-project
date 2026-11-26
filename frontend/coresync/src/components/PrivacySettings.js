import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../context/AuthContext';
import { consentAPICall } from '../util/api/user.api';

/**
 * Settings › Privacy (plans/11 I-14.05). The analytics switch is saved at once as a
 * consent record (kind `analytics`); it is off by default. Off: usage events are
 * anonymous and only counted in aggregates. On: they're linked to a pseudonymous id
 * (never the account id or email), which helps us see what works for returning users.
 */
export default function PrivacySettings() {
  const { t } = useTranslation('settings');
  const { profile, setProfile } = useAuth();
  const [state, setState] = useState({ saving: false, error: null, saved: false });
  if (!profile) return null;

  const onChange = (event) => {
    const granted = event.target.checked;
    setState({ saving: true, error: null, saved: false });
    consentAPICall(profile._id, profile.token, 'analytics', granted, 'settings', () => {
      setProfile({ ...profile, analytics_consent: granted });
      setState({ saving: false, error: null, saved: true });
    }, (error) => setState({
      saving: false, saved: false, error: error?.message || t('privacy.save_failed'),
    }));
  };

  return (
    <div className="mb-3">
      <Form.Check
        type="switch"
        id="analytics-consent-switch"
        className="mt-3"
        checked={!!profile.analytics_consent}
        disabled={state.saving}
        onChange={onChange}
        label={t('privacy.analytics')}
        aria-describedby="analyticsConsentHelp"
      />
      <Form.Text className="fw-light helper-text" id="analyticsConsentHelp" muted>
        {t('privacy.analytics_help')}
      </Form.Text>
      {state.error && <Alert variant="danger" className="mt-2 mb-0">{state.error}</Alert>}
      {state.saved && <div role="status" className="mt-2 small text-success">{t('privacy.saved')}</div>}
    </div>
  );
}
