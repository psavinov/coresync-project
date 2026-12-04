import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { getProfileAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import CityPicker from './CityPicker';

/** The profile's city (I-05.19): loaded from and saved to `profiles.city_id` at once, like the other social fields. */
export default function CitySetting({ profileDoc, onSaved }) {
  const { profile } = useAuth();
  const { t } = useTranslation('settings');
  const [cityId, setCityId] = useState(profileDoc?.city_id ?? null);
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (profileDoc !== undefined) { setCityId(profileDoc?.city_id ?? null); return undefined; }
    let alive = true;
    getProfileAPICall(profile._id, profile.token).then((doc) => { if (alive) setCityId(doc.city_id ?? null); })
      .catch(() => {});
    return () => { alive = false; };
  }, [profile._id, profile.token, profileDoc]);

  const save = (next) => {
    setBusy(true);
    updateProfileFieldsAPICall(profile._id, profile.token, { city_id: next })
      .then((doc) => { setCityId(doc.city_id ?? null); setStatus(t('city.saved')); onSaved?.(doc); })
      .catch((error) => setStatus(error?.message || t('save_failed')))
      .finally(() => setBusy(false));
  };

  return (
    <>
      <CityPicker token={profile.token} value={cityId} onChange={save} disabled={busy} />
      {status && <div className="small mb-3" role="status">{status}</div>}
    </>
  );
}
