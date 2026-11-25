import React, { useState } from 'react';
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
      saving: false, saved: false, error: error?.message || 'Could not save, please try again.',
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
        label="Use my activity to improve CoreSync"
        aria-describedby="analyticsConsentHelp"
      />
      <Form.Text className="fw-light helper-text" id="analyticsConsentHelp" muted>
        Off: we only count anonymous, aggregated usage. On: your usage is linked to a random pseudonymous id
        (never your name or email) so we can see which features help people keep going. You can change this any time.
      </Form.Text>
      {state.error && <Alert variant="danger" className="mt-2 mb-0">{state.error}</Alert>}
      {state.saved && <div role="status" className="mt-2 small text-success">Saved.</div>}
    </div>
  );
}
