import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../../context/AuthContext';
import { consentAPICall } from '../../util/api/user.api';
import { getProfileAPICall, previewCardAPICall, socialEligibilityAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import CitySetting from './CitySetting';
import { FlagLabel } from '../LanguageSelector';
import Button from 'react-bootstrap/Button';
import CommunitySetup from './CommunitySetup';
import PreviewCard from './PreviewCard';
import { INTENTS, LIFE_STAGES, MATCH_LANGUAGES, SHOW_FLAGS } from './socialOptions';

const INVITES_FROM = ['matches', 'same_country', 'nobody'];
const SAVE_DELAY_MS = 500;
export const BIO_MAX = 160;                       // = the API's limit (db/model/profile.py)
// B-044: each "Add: …" item of the completeness hint moves focus to its field.
const FIELD_TARGETS = {
  intents: '[data-field="intents"] input', languages: '[data-field="languages"] input', life_stage: '#life-stage',
  city: '[data-field="city"] input', bio: '#profile-bio',
};

/** Card completeness, shown only in this tab (plans/05 §5.6): what makes a card worth inviting. */
export function completeness(doc) {
  const checks = {
    intents: (doc?.intents || []).length > 0,
    languages: (doc?.languages || []).length > 0,
    life_stage: Boolean(doc?.life_stage),
    city: Boolean(doc?.city_id),
    bio: Boolean(doc?.bio),
  };
  const missing = Object.keys(checks).filter((key) => !checks[key]);
  return { percent: Math.round((100 * (5 - missing.length)) / 5), missing };
}

/**
 * Settings › Social & privacy (I-05.17, plans/05 §5.3, §5.6): opt-in (consent + discoverable), what you're looking
 * for, city, and per-field visibility, next to a live "this is how others see you" card. The card comes from the
 * server (`POST /profile/preview`, the same anonymous serializer and k-anonymity rule as suggestions), so it can't
 * drift from what others really see. Every change saves on its own after a short pause.
 */
export default function SocialPrivacySettings() {
  const { profile, setProfile } = useAuth();
  const { t, i18n } = useTranslation(['settings', 'canvas']);   // canvas: focus-area names (B-034)
  const [doc, setDoc] = useState(null);
  const [preview, setPreview] = useState(null);
  const [eligibility, setEligibility] = useState(null);
  const [status, setStatus] = useState('');
  const [setup, setSetup] = useState(false);
  const [bio, setBio] = useState(null);           // the draft while typing; saved on blur (B-044)
  const [bioError, setBioError] = useState('');
  const pending = useRef({});
  const timer = useRef(null);
  const languageNames = useMemo(() => {
    try { return new Intl.DisplayNames([i18n.language || 'en'], { type: 'language' }); } catch { return null; }
  }, [i18n.language]);

  const refreshPreview = useCallback((draft = {}) => {
    previewCardAPICall(profile._id, profile.token, draft).then(setPreview).catch(() => {});
  }, [profile._id, profile.token]);

  useEffect(() => {
    let alive = true;
    getProfileAPICall(profile._id, profile.token).then((loaded) => { if (alive) setDoc(loaded); }).catch(() => {});
    socialEligibilityAPICall(profile._id, profile.token).then((e) => { if (alive) setEligibility(e); }).catch(() => {});
    refreshPreview();
    return () => { alive = false; clearTimeout(timer.current); };
  }, [profile._id, profile.token, refreshPreview]);

  const flush = useCallback(() => {
    const patch = pending.current;
    pending.current = {};
    updateProfileFieldsAPICall(profile._id, profile.token, patch)
      .then((saved) => { setDoc(saved); setBio(null); setBioError(''); setStatus(t('social_profile.saved')); refreshPreview(); })
      .catch((error) => {
        const fields = error?.body?.fields || [];
        if (fields.some((f) => f.field === 'bio')) {
          setBioError(t(fields.some((f) => f.rule === 'content') ? 'social_profile.bio_rejected' : 'social_profile.bio_too_long', { max: BIO_MAX }));
        } else setStatus(error?.message || t('save_failed'));
        getProfileAPICall(profile._id, profile.token).then(setDoc).catch(() => {});
        if (error?.body?.reasons) setEligibility({ eligible: false, reasons: error.body.reasons });
      });
  }, [profile._id, profile.token, refreshPreview, t]);

  // B-082: a change still waiting for the autosave is sent when the settings close (unmount) or the page goes away
  // (reload, closed tab: `pagehide`, with keepalive so the browser completes the request).
  const leaveRef = useRef(null);
  leaveRef.current = () => {
    clearTimeout(timer.current);
    const patch = pending.current;
    if (!Object.keys(patch).length) return;
    pending.current = {};
    updateProfileFieldsAPICall(profile._id, profile.token, patch, { keepalive: true }).catch(() => {});
  };
  useEffect(() => {
    const leave = () => leaveRef.current();
    window.addEventListener('pagehide', leave);
    return () => { window.removeEventListener('pagehide', leave); leave(); };
  }, []);

  const change = (patch) => {
    setDoc((current) => merge(current, patch));
    pending.current = merge(pending.current, patch);
    refreshPreview(pending.current);
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, SAVE_DELAY_MS);
  };

  const setConsent = (granted) => {
    consentAPICall(profile._id, profile.token, 'matching_values', granted, 'settings', () => {
      getProfileAPICall(profile._id, profile.token).then(setDoc).catch(() => {});
      socialEligibilityAPICall(profile._id, profile.token).then(setEligibility).catch(() => {});
      setProfile?.({ ...profile });
    }, (error) => setStatus(error?.message || t('save_failed')));
  };

  if (!doc) return <div role="status" className="text-muted small">{t('social_profile.loading')}</div>;
  if (setup) {
    return (
      <CommunitySetup initial={doc} onCancel={() => setSetup(false)}
        onDone={(saved) => { setDoc(saved); setSetup(false); setStatus(t('community_setup.joined')); refreshPreview();
          socialEligibilityAPICall(profile._id, profile.token).then(setEligibility).catch(() => {}); }} />
    );
  }
  const social = doc.social || {};
  const show = social.show || {};
  const consent = Boolean(social.consent_matching_values?.granted);
  const toggle = (list, item) => (list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  const blocking = (eligibility?.reasons || []).filter((r) => r.code !== 'MATCHING_CONSENT_MISSING');
  const { percent, missing } = completeness(doc);
  const bioDraft = bio ?? doc.bio ?? '';
  const saveBio = () => {
    if (bio === null || bio.trim() === (doc.bio || '')) return;
    change({ bio: bio.trim() || null });
  };
  const goTo = (field) => {
    const target = document.querySelector(FIELD_TARGETS[field]);
    target?.scrollIntoView?.({ block: 'center' });
    target?.focus();
  };

  return (
    <div className="d-flex flex-column flex-lg-row gap-4">
      <div className="flex-grow-1">
        <h3 className="h6">{t('social_profile.visibility_title')}</h3>
        {!social.discoverable && (
          <div className="mb-3">
            <Button size="sm" onClick={() => setSetup(true)}>{t('community_setup.start')}</Button>
            <Form.Text className="d-block" muted>{t('community_setup.start_help')}</Form.Text>
          </div>
        )}
        <Form.Check type="switch" id="matching-consent" checked={consent} label={t('social_profile.consent')}
          aria-describedby="matching-consent-help" onChange={(event) => setConsent(event.target.checked)} />
        <Form.Text id="matching-consent-help" className="d-block mb-2" muted>{t('social_profile.consent_help')}</Form.Text>
        <Form.Check type="switch" id="discoverable" checked={Boolean(social.discoverable)}
          disabled={!consent || (!social.discoverable && blocking.length > 0)} label={t('social_profile.discoverable')}
          onChange={(event) => change({ social: { discoverable: event.target.checked } })} />
        {!social.discoverable && blocking.length > 0 && (
          <ul className="small text-muted mt-1" aria-label={t('social_profile.not_yet')}>
            {blocking.map((reason) => <li key={reason.code}>{t(`social_profile.reason.${reason.code.toLowerCase()}`, reason.params)}</li>)}
          </ul>
        )}

        <Form.Group className="mt-3" controlId="profile-bio">
          <Form.Label>{t('social_profile.bio_label')}</Form.Label>
          <Form.Control as="textarea" rows={2} maxLength={BIO_MAX} value={bioDraft} isInvalid={Boolean(bioError)}
            placeholder={t('social_profile.bio_placeholder')} aria-describedby="profile-bio-help profile-bio-count"
            onChange={(event) => { setBio(event.target.value); setBioError(''); }} onBlur={saveBio} />
          <div className="d-flex gap-2">
            <Form.Text id="profile-bio-help" className="flex-grow-1" muted>{t('social_profile.bio_help')}</Form.Text>
            <Form.Text id="profile-bio-count" muted aria-live="polite">
              {t('social_profile.bio_count', { count: bioDraft.length, max: BIO_MAX })}
            </Form.Text>
          </div>
          {bioError && <Form.Control.Feedback type="invalid" className="d-block" role="alert">{bioError}</Form.Control.Feedback>}
        </Form.Group>

        <Form.Group as="fieldset" className="mt-3" data-field="intents">
          <Form.Label as="legend" className="h6">{t('social_profile.intents')}</Form.Label>
          {INTENTS.map((intent) => (
            <Form.Check key={intent} id={`intent-${intent}`} label={t(`social_profile.intent.${intent}`)}
              checked={(doc.intents || []).includes(intent)}
              onChange={() => change({ intents: toggle(doc.intents || [], intent) })} />
          ))}
        </Form.Group>

        <Form.Group className="mt-3" controlId="life-stage">
          <Form.Label>{t('social_profile.life_stage')}</Form.Label>
          <Form.Select value={doc.life_stage || ''} onChange={(event) => change({ life_stage: event.target.value || null })}>
            <option value="">{t('social_profile.life_stage_none')}</option>
            {LIFE_STAGES.map((stage) => <option key={stage} value={stage}>{t(`social_profile.stage.${stage}`)}</option>)}
          </Form.Select>
        </Form.Group>

        <Form.Group as="fieldset" className="mt-3" data-field="languages">
          <Form.Label as="legend" className="h6">{t('social_profile.languages')}</Form.Label>
          <div className="d-flex flex-wrap gap-3">
            {MATCH_LANGUAGES.map((code) => (
              <Form.Check key={code} id={`match-lang-${code}`} lang={code}
                label={<FlagLabel code={code}>{languageNames?.of(code) || code}</FlagLabel>} checked={(doc.languages || []).includes(code)}
                onChange={() => change({ languages: toggle(doc.languages || [], code) })} />
            ))}
          </div>
        </Form.Group>

        <div className="mt-3" data-field="city"><CitySetting profileDoc={doc} onSaved={(saved) => { setDoc(saved); refreshPreview(); }} /></div>

        <Form.Group as="fieldset" className="mt-2">
          <Form.Label as="legend" className="h6">{t('social_profile.show_title')}</Form.Label>
          {SHOW_FLAGS.map((flag) => (
            <Form.Check key={flag} type="switch" id={`show-${flag}`} label={t(`social_profile.show.${flag}`)}
              checked={Boolean(show[flag])} onChange={(event) => change({ social: { show: { [flag]: event.target.checked } } })} />
          ))}
        </Form.Group>

        <Form.Group className="mt-3" controlId="invites-from">
          <Form.Label>{t('social_profile.invites_from')}</Form.Label>
          <Form.Select value={social.invites_from || 'matches'} onChange={(event) => change({ social: { invites_from: event.target.value } })}>
            {INVITES_FROM.map((value) => <option key={value} value={value}>{t(`social_profile.invites.${value}`)}</option>)}
          </Form.Select>
        </Form.Group>
        {status && <div className="small mt-2" role="status">{status}</div>}
      </div>

      <aside className="flex-shrink-0" style={{ maxWidth: '20rem' }} aria-labelledby="card-preview-title">
        <h3 className="h6" id="card-preview-title">{t('social_profile.preview_title')}</h3>
        <div className="border rounded p-3" data-testid="card-preview">
          {preview ? <PreviewCard preview={preview} languageNames={languageNames} seed={profile._id} /> : null}
        </div>
        {percent < 100 && (
          <p className="small text-muted mt-2" data-testid="completeness">
            {t('social_profile.completeness', { percent })}{' '}
            {missing.map((field, index) => (
              <span key={field}>
                {index > 0 && ', '}
                <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={() => goTo(field)}>
                  {t(`social_profile.missing.${field}`)}
                </button>
              </span>
            ))}
          </p>
        )}
      </aside>
    </div>
  );
}

function merge(base, patch) {
  const out = { ...(base || {}) };
  Object.entries(patch || {}).forEach(([key, value]) => {
    out[key] = value && typeof value === 'object' && !Array.isArray(value) ? merge(out[key], value) : value;
  });
  return out;
}
