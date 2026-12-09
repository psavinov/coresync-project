import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { consentAPICall } from '../util/api/user.api';

/**
 * A Settings switch saved at once as a consent record of `kind` (source `settings`), mirrored on the profile as
 * `field`. Returns `[state, onChange]`; `state` is `{ saving, error, saved }`.
 */
export default function useConsentSwitch(kind, field) {
  const { t } = useTranslation('settings');
  const { profile, setProfile } = useAuth();
  const [state, setState] = useState({ saving: false, error: null, saved: false });

  const onChange = (event) => {
    const granted = event.target.checked;
    setState({ saving: true, error: null, saved: false });
    consentAPICall(profile._id, profile.token, kind, granted, 'settings', () => {
      setProfile({ ...profile, [field]: granted });
      setState({ saving: false, error: null, saved: true });
    }, (error) => setState({
      saving: false, saved: false, error: error?.message || t('privacy.save_failed'),
    }));
  };
  return [state, onChange];
}
