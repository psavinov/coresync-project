import { useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../../context/AuthContext';
import { consentAPICall } from '../../util/api/user.api';
import { previewCardAPICall, socialEligibilityAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import PreviewCard from './PreviewCard';
import { INTENTS, MATCH_LANGUAGES } from './socialOptions';
import { FlagLabel } from '../LanguageSelector';
import Notice from '../common/Notice';

const STEPS = ['consent', 'about', 'preview'];
// Reasons the setup can't get past; consent is what step 1 itself asks for.
const HARD_STOPS = new Set(['SOCIAL_AGE_RESTRICTED', 'EMAIL_NOT_VERIFIED']);

function consent(profileId, token) {
  return new Promise((resolve, reject) => {
    consentAPICall(profileId, token, 'matching_values', true, 'community_setup', resolve, reject);
  });
}

/**
 * "Enable Community" (I-05.18, plans/05 §5.6): consent → what you're looking for and languages → your card.
 * Nothing is saved until "Join": then the consent is recorded and one profile update sets intents, languages and
 * `discoverable` together. Cancelling at any step leaves the user exactly as private as before.
 * Under-18 or unverified accounts get a clear message on step 1 and can't continue.
 */
export default function CommunitySetup({ initial = {}, onDone, onCancel }) {
  const { profile } = useAuth();
  const { t, i18n } = useTranslation('settings');
  const [step, setStep] = useState(0);
  const [agreed, setAgreed] = useState(false);
  const [intents, setIntents] = useState(initial.intents || []);
  const [languages, setLanguages] = useState(initial.languages?.length ? initial.languages
    : [String(i18n.language || 'en').split('-')[0]]);
  const [eligibility, setEligibility] = useState(null);
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const heading = useRef(null);
  const languageNames = useMemo(() => {
    try { return new Intl.DisplayNames([i18n.language || 'en'], { type: 'language' }); } catch { return null; }
  }, [i18n.language]);

  useEffect(() => {
    socialEligibilityAPICall(profile._id, profile.token).then(setEligibility).catch(() => setEligibility({ reasons: [] }));
  }, [profile._id, profile.token]);

  useEffect(() => { heading.current?.focus(); }, [step]);

  useEffect(() => {
    if (STEPS[step] !== 'preview') return;
    previewCardAPICall(profile._id, profile.token, { intents, languages }).then(setPreview).catch(() => {});
  }, [step, intents, languages, profile._id, profile.token]);

  const reasons = (eligibility?.reasons || []).filter((r) => r.code !== 'MATCHING_CONSENT_MISSING');
  const hardStop = reasons.filter((r) => HARD_STOPS.has(r.code));
  const toggle = (list, setList, item) => setList(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  const canNext = STEPS[step] === 'consent' ? agreed && eligibility && reasons.length === 0
    : STEPS[step] === 'about' ? intents.length > 0 && languages.length > 0 : true;

  const join = async () => {
    setBusy(true);
    setError('');
    try {
      await consent(profile._id, profile.token);
      const saved = await updateProfileFieldsAPICall(profile._id, profile.token,
        { intents, languages, social: { discoverable: true } });
      onDone?.(saved);
    } catch (failure) {
      setError(failure?.message || t('save_failed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby="community-setup-title" className="border rounded p-3" data-testid="community-setup">
      <p className="small text-muted mb-1">{t('community_setup.progress', { step: step + 1, total: STEPS.length })}</p>
      <h3 className="h5" id="community-setup-title" tabIndex={-1} ref={heading}>
        {t(`community_setup.${STEPS[step]}.title`)}
      </h3>

      {STEPS[step] === 'consent' && (
        <>
          <p>{t('community_setup.consent.body')}</p>
          {hardStop.length > 0 ? (
            <Notice variant="warning" role="alert">
              {hardStop.map((r) => <p key={r.code} className="mb-1">{t(`social_profile.reason.${r.code.toLowerCase()}`, r.params)}</p>)}
            </Notice>
          ) : reasons.length > 0 ? (
            <ul className="small text-muted" aria-label={t('social_profile.not_yet')}>
              {reasons.map((r) => <li key={r.code}>{t(`social_profile.reason.${r.code.toLowerCase()}`, r.params)}</li>)}
            </ul>
          ) : (
            <Form.Check id="community-consent" checked={agreed} onChange={(event) => setAgreed(event.target.checked)}
              label={t('social_profile.consent')} />
          )}
          <p className="small text-muted mt-2">{t('social_profile.consent_help')}</p>
        </>
      )}

      {STEPS[step] === 'about' && (
        <>
          <Form.Group as="fieldset">
            <Form.Label as="legend" className="h6">{t('social_profile.intents')}</Form.Label>
            {INTENTS.map((intent) => (
              <Form.Check key={intent} id={`setup-intent-${intent}`} label={t(`social_profile.intent.${intent}`)}
                checked={intents.includes(intent)} onChange={() => toggle(intents, setIntents, intent)} />
            ))}
          </Form.Group>
          <Form.Group as="fieldset" className="mt-3">
            <Form.Label as="legend" className="h6">{t('social_profile.languages')}</Form.Label>
            <div className="d-flex flex-wrap gap-3">
              {MATCH_LANGUAGES.map((code) => (
                <Form.Check key={code} id={`setup-lang-${code}`} lang={code} label={<FlagLabel code={code}>{languageNames?.of(code) || code}</FlagLabel>}
                  checked={languages.includes(code)} onChange={() => toggle(languages, setLanguages, code)} />
              ))}
            </div>
          </Form.Group>
        </>
      )}

      {STEPS[step] === 'preview' && (
        <>
          <p>{t('community_setup.preview.body')}</p>
          <div className="border rounded p-3 mb-2" data-testid="setup-preview" style={{ maxWidth: '20rem' }}>
            {preview && <PreviewCard preview={preview} languageNames={languageNames} seed={profile._id} />}
          </div>
          <p className="small text-muted">{t('community_setup.preview.later')}</p>
        </>
      )}

      {error && <div className="text-danger small mb-2" role="alert">{error}</div>}
      <div className="d-flex flex-wrap gap-2 mt-3">
        <Button variant="ghost" className="me-auto" onClick={onCancel} disabled={busy}>{t('community_setup.cancel')}</Button>
        {step > 0 && <Button variant="ghost" onClick={() => setStep(step - 1)} disabled={busy}>{t('community_setup.back')}</Button>}
        {step < STEPS.length - 1
          ? <Button onClick={() => setStep(step + 1)} disabled={!canNext}>{t('community_setup.next')}</Button>
          : <Button onClick={join} disabled={busy}>{t('community_setup.join')}</Button>}
      </div>
    </section>
  );
}
