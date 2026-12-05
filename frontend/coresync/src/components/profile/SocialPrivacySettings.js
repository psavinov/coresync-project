import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../../context/AuthContext';
import { consentAPICall } from '../../util/api/user.api';
import { getProfileAPICall, previewCardAPICall, socialEligibilityAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import CitySetting from './CitySetting';
import { FlagLabel } from '../LanguageSelector';
import Avatar from '../common/Avatar';
import Button from 'react-bootstrap/Button';
import CommunitySetup from './CommunitySetup';

export const INTENTS = ['accountability_partner', 'mentor', 'mentee', 'discussion', 'local_meetups', 'just_browsing'];
export const LIFE_STAGES = ['student', 'early_career', 'established_career', 'career_change', 'parent_young_kids',
  'entrepreneur', 'retired', 'other'];
export const MATCH_LANGUAGES = ['en', 'es', 'ru', 'fr', 'de', 'it', 'pt', 'uk', 'pl', 'tr', 'ar', 'he', 'zh'];
export const SHOW_FLAGS = ['values', 'goals_categories', 'life_stage', 'city', 'age_bracket', 'bio'];
const INVITES_FROM = ['matches', 'same_country', 'nobody'];
const SAVE_DELAY_MS = 500;
const DOT = ' \u00b7 ';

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
      .then((saved) => { setDoc(saved); setStatus(t('social_profile.saved')); refreshPreview(); })
      .catch((error) => {
        setStatus(error?.message || t('save_failed'));
        getProfileAPICall(profile._id, profile.token).then(setDoc).catch(() => {});
        if (error?.body?.reasons) setEligibility({ eligible: false, reasons: error.body.reasons });
      });
  }, [profile._id, profile.token, refreshPreview, t]);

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

        <Form.Group as="fieldset" className="mt-3">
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

        <Form.Group as="fieldset" className="mt-3">
          <Form.Label as="legend" className="h6">{t('social_profile.languages')}</Form.Label>
          <div className="d-flex flex-wrap gap-3">
            {MATCH_LANGUAGES.map((code) => (
              <Form.Check key={code} id={`match-lang-${code}`} lang={code}
                label={<FlagLabel code={code}>{languageNames?.of(code) || code}</FlagLabel>} checked={(doc.languages || []).includes(code)}
                onChange={() => change({ languages: toggle(doc.languages || [], code) })} />
            ))}
          </div>
        </Form.Group>

        <div className="mt-3"><CitySetting profileDoc={doc} onSaved={(saved) => { setDoc(saved); refreshPreview(); }} /></div>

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
          {preview ? <PreviewCard preview={preview} t={t} languageNames={languageNames} seed={profile._id} /> : null}
        </div>
        {percent < 100 && (
          <p className="small text-muted mt-2" data-testid="completeness">
            {t('social_profile.completeness', { percent })}{' '}
            {missing.map((field) => t(`social_profile.missing.${field}`)).join(', ')}
          </p>
        )}
      </aside>
    </div>
  );
}

export function PreviewCard({ preview, t, languageNames, seed }) {
  const { card, alias, labels } = preview;
  const values = (card.top_values || []).map((key) => labels?.top_values?.[key] || key);
  return (
    <>
      <div className="d-flex align-items-center gap-2 mb-2">
        <Avatar seed={`card-${seed}`} size={36} />
        <strong>{alias}</strong>
      </div>
      {values.length > 0 && <p className="mb-1">{values.join(', ')}</p>}
      {(card.focus_areas || []).length > 0 && (
        <p className="mb-1 small">{card.focus_areas.map((c) => t(`canvas:category.${c}`, c)).join(DOT)}</p>
      )}
      {(card.intents || []).length > 0 && (
        <p className="mb-1 small">{card.intents.map((i) => t(`social_profile.intent.${i}`)).join(DOT)}</p>
      )}
      {card.life_stage && <p className="mb-1 small">{t(`social_profile.stage.${card.life_stage}`)}</p>}
      {(card.languages || []).length > 0 && (
        <p className="mb-1 small">{card.languages.map((code) => languageNames?.of(code) || code).join(', ')}</p>
      )}
      {(card.country || card.city_id) && (
        <p className="mb-1 small">{[labels?.city, card.country].filter(Boolean).join(', ')}</p>
      )}
      {preview.city_generalised && <p className="mb-1 small text-muted">{t('social_profile.city_generalised')}</p>}
      {card.age_bracket && <p className="mb-1 small">{card.age_bracket}</p>}
      {card.bio && <p className="mb-0 small fst-italic">{card.bio}</p>}
    </>
  );
}

function merge(base, patch) {
  const out = { ...(base || {}) };
  Object.entries(patch || {}).forEach(([key, value]) => {
    out[key] = value && typeof value === 'object' && !Array.isArray(value) ? merge(out[key], value) : value;
  });
  return out;
}
