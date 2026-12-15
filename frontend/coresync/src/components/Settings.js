import { useAuth } from '../context/AuthContext';
import { useTranslation } from 'react-i18next';
import AccountSecurity from './AccountSecurity';
import PrivacySettings from './PrivacySettings';
import AiSettings from './ai/AiSettings';
import SubscriptionSettings from '../billing/SubscriptionSettings';
import StaffLinks from './StaffLinks';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import Alert from 'react-bootstrap/Alert';
import { useEffect, useState } from 'react';
import clone from 'lodash/clone';
import { toApiDate, toDate } from '../util/dates';
import DateField from './common/DateField';
import Form from 'react-bootstrap/Form';
import Nav from 'react-bootstrap/Nav';
import Tab from 'react-bootstrap/Tab';
import DialogShell from './common/DialogShell';
import { cancelPendingEmailAPICall } from '../util/api/user.api';
import Icon from './common/Icon';
import LoadingOverlay from './common/LoadingOverlay';
import useReauth from './reauth/useReauth';
import SocialPrivacySettings from './profile/SocialPrivacySettings';
import { FLAGS, useFlag } from '../context/useFlag';
import AvatarSetting from './profile/AvatarSetting';
import { FlagLabel, LANGUAGE_NAMES } from './LanguageSelector';
import { useLanguageSync } from './LanguageSync';
import NotificationSettings from './NotificationSettings';
import { FieldError, useFieldErrors } from './common/FormErrors';
import { SELECTABLE_LANGUAGES, setLanguage } from '../i18n';
import { useTheme } from '../theme/ThemeContext';
import { osPrefersReducedMotion, setReduceMotion, storedReduceMotion } from '../util/motion';
import AppButton from './common/Button';
import Hint from '../hints/Hint';
import { useHints } from '../hints/HintsProvider';

// Only these fields are sent on save (FE-11); token, _id, source, dates are server-owned.
// I-05.21: gender and age range are no longer collected; I-05.19: the free-text location became the city picker.
export const EDITABLE_FIELDS = ['name', 'email', 'date_of_birth', 'subscribed_to_news'];

/**
 * Settings tabs (I-05.16, plans/05 §5.6): each is a route, /settings/<tab>, so a tab can be linked to directly.
 * Older links keep working: general → profile, privacy → social, security → account.
 */
export const SETTINGS_TABS = ['profile', 'social', 'account', 'subscription', 'notifications', 'language', 'appearance'];
const TAB_ALIASES = { general: 'profile', privacy: 'social', security: 'account' };
const SAVED_TABS = new Set(['profile', 'account']);   // the other tabs save as you go
const THEMES = [['light', 'sun'], ['dark', 'moon'], ['system', 'monitor']];

export function resolveSettingsTab(tab) {
  const key = TAB_ALIASES[tab] || tab;
  return SETTINGS_TABS.includes(key) ? key : 'profile';
}

function LanguageTab() {
  const { t, i18n } = useTranslation('settings');
  const saveChoice = useLanguageSync();
  const current = String(i18n.language || 'en').split('-')[0];
  return (
    <Form.Group as="fieldset">
      <Form.Label as="legend" className="fs-6">{t('language_tab.label')}</Form.Label>
      {SELECTABLE_LANGUAGES.map((lang) => (
        <Form.Check key={lang} name="settings-language" id={`settings-language-${lang}`}>
            <Form.Check.Input type="radio" checked={current === lang} lang={lang} onChange={() => { setLanguage(lang); saveChoice(lang); }} />
            <Form.Check.Label>
              <FlagLabel code={lang}>{LANGUAGE_NAMES[lang] || lang}</FlagLabel>
            </Form.Check.Label>
          </Form.Check>
      ))}
      <Form.Text className="fw-light helper-text" muted>{t('language_tab.help')}</Form.Text>
    </Form.Group>
  );
}

/** A tiny card mock painted in one theme: the subtree's `data-bs-theme` makes every token resolve to that theme. */
function ThemeMock({ theme }) {
  return (
    <div data-bs-theme={theme} className="bg-body-tertiary border rounded p-2 flex-fill" aria-hidden="true">
      <div className="bg-body border rounded p-2">
        <div className="bg-primary rounded mb-1" style={{ height: '0.4rem', width: '60%' }} />
        <div className="bg-secondary-subtle rounded mb-1" style={{ height: '0.3rem' }} />
        <div className="bg-secondary-subtle rounded" style={{ height: '0.3rem', width: '80%' }} />
      </div>
    </div>
  );
}

/** DS-20: contextual tips on / off (instant, so a switch) and "Show all tips again". */
function TipsSetting() {
  const { t } = useTranslation('settings');
  const { off, setOff, reset, dismissedCount } = useHints();
  const [resetDone, setResetDone] = useState(false);
  return (
    <div className="mt-4">
      <Form.Check type="switch" id="settings-tips" label={t('appearance.tips')} checked={!off}
        aria-describedby="tips-help" onChange={(event) => { setOff(!event.target.checked); setResetDone(false); }} />
      <Form.Text id="tips-help" className="fw-light helper-text" muted>{t('appearance.tips_help')}</Form.Text>
      <Hint id="settings.tips" when={dismissedCount >= 3} />
      <div className="d-flex align-items-center gap-2 mt-2">
        <Button size="sm" variant="ghost" onClick={() => { reset(); setResetDone(true); }}>{t('appearance.tips_reset')}</Button>
        {resetDone && <span className="small text-muted" role="status">{t('appearance.tips_reset_done')}</span>}
      </div>
    </div>
  );
}

/** Opening the privacy settings retires the community privacy tip (DS-20). */
function RetirePrivacyTip() {
  const { done } = useHints();
  useEffect(() => { done('community.privacy'); }, [done]);
  return null;
}

function AppearanceTab() {
  const { t } = useTranslation('settings');
  const { preference, setPreference, syncError } = useTheme();
  const osReduce = osPrefersReducedMotion();
  const [reduce, setReduce] = useState(() => osReduce || storedReduceMotion());
  return (
    <>
      <fieldset>
        <legend className="fs-6">{t('appearance.label')}</legend>
        <div className="d-flex flex-wrap gap-2">
          {THEMES.map(([value, icon]) => (
            <label key={value} htmlFor={`settings-theme-${value}`} data-testid={`theme-tile-${value}`}
              className={`border rounded p-2 d-flex flex-column gap-2 flex-fill ${preference === value ? 'border-primary border-2' : ''}`}
              style={{ minWidth: '7.5rem', cursor: 'pointer' }}>
              <span className="d-flex gap-1">
                {value === 'system' ? <><ThemeMock theme="light" /><ThemeMock theme="dark" /></> : <ThemeMock theme={value} />}
              </span>
              <span className="d-flex align-items-center gap-1">
                <input type="radio" className="form-check-input mt-0" name="settings-theme" id={`settings-theme-${value}`}
                  value={value} checked={preference === value} onChange={() => setPreference(value)} />
                <Icon name={icon} />
                {t(`common:theme.${value}`)}
              </span>
            </label>
          ))}
        </div>
        <Form.Text className="fw-light helper-text" muted>{t('appearance.help')}</Form.Text>
        {syncError && <div className="text-danger small" role="status">{t('common:theme.sync_failed')}</div>}
      </fieldset>
      <Form.Check type="switch" id="settings-reduce-motion" className="mt-4" label={t('appearance.reduce_motion')}
        checked={reduce} disabled={osReduce} aria-describedby="reduce-motion-help"
        onChange={(event) => { setReduceMotion(event.target.checked); setReduce(event.target.checked); }} />
      <Form.Text id="reduce-motion-help" className="fw-light helper-text" muted>
        {osReduce ? t('appearance.reduce_motion_os') : t('appearance.reduce_motion_help')}
      </Form.Text>
      <TipsSetting />
    </>
  );
}

function Settings ({setOpenSettings, tab, onTabChange, sectionLinked = false}) {
  const { profile, updateProfile, setProfile } = useAuth();
  const { t } = useTranslation('settings');
  const socialOn = useFlag(FLAGS.SOCIAL, false) === true;
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [updatedProfile, setUpdatedProfile] = useState(clone(profile));
  // Routed (CanvasRoute passes `tab` from the URL) or local state when rendered on its own.
  const [localSection, setLocalSection] = useState('profile');
  const section = resolveSettingsTab(tab ?? localSection);
  const setSection = onTabChange || setLocalSection;
  // Phones show the section list first unless a section was linked to (/settings/<tab>).
  const [mobileView, setMobileView] = useState(sectionLinked ? 'detail' : 'list');
  const { guarded, reauthDialog } = useReauth();   // I-13.06: an email change needs a recent login

  // B-071: an empty name is caught here, next to the field, instead of as a server error in a toast.
  const problems = (updatedProfile.name || '').trim() ? [] : [{ field: 'username', message: t('general.name_required') }];
  const validation = useFieldErrors(problems);

  const handleSave = () => {
    if (!validation.validate()) {
      setSection('profile');
      setMobileView('detail');
      return;
    }
    setLoading(true);
    const update = Object.fromEntries(EDITABLE_FIELDS.map((field) => [field, updatedProfile[field] ?? null]));
    guarded((token, ok, fail) => updateProfile(profile._id, token, update, ok, fail), (saved) => {
      // B-018: a new address waits for its confirmation link; the account keeps the current one meanwhile.
      setSuccessMessage(saved.pending_email && update.email !== profile.email
        ? t('saved_email_pending', { email: saved.pending_email, current: saved.email })
        : t('saved'));
      setUpdatedProfile((current) => ({ ...current, email: saved.email, pending_email: saved.pending_email }));
      setLoading(false);
    }, (error) => {
      setLoading(false);
      if (error?.code !== 'REAUTH_CANCELLED') setErrorMessage(error?.message || t('save_failed'));
    }
  )};

  const cancelEmailChange = () => {
    cancelPendingEmailAPICall(profile._id, profile.token, () => {
      setProfile({ ...profile, pending_email: null });
      setUpdatedProfile((current) => ({ ...current, pending_email: null }));
      setSuccessMessage(t('general.email_change_cancelled'));
    }, (error) => setErrorMessage(error?.message || t('save_failed')));
  };


  return (
    <DialogShell className={`settings-modal ${mobileView === 'list' ? 'is-list' : ''}`} onClose={loading ? undefined : () => setOpenSettings(false)} labelledBy="settings-title">
      <Modal.Dialog centered={true} fullscreen="sm-down" size="xl">
      {loading && <LoadingOverlay />}
        <Modal.Header closeButton={!loading} closeLabel={t('common:action.close')} onHide={() => setOpenSettings(false)}>
          <Modal.Title as="h2" id="settings-title" className="h4">{profile.name}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
              {errorMessage && (
              <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                  <Icon name="frown" className="me-2 mb-2" /><b>{errorMessage}</b>
              </Alert>
              )}

              {successMessage && (
              <Alert variant="success" onClose={() => setSuccessMessage('')} dismissible>
                  <Icon name="smile" className="me-2 mb-2" /><b>{successMessage}</b>
              </Alert>
              )}

              {/* DS-14: section nav on the left (≥ 576 px); on phones a list of sections, then one section with a back link. */}
              <Tab.Container id="settings-tabs" activeKey={section}
                onSelect={(selectedSection) => { setSection(selectedSection); setMobileView('detail'); }}>
              <div className={`cs-settings ${mobileView === 'list' ? 'is-list' : 'is-detail'}`}>
                <Nav className="cs-section-nav" aria-label={t('tabs.label')}>
                  {SETTINGS_TABS.map((key) => (
                    <Nav.Item key={key}>
                      <Nav.Link eventKey={key}>
                        {t(`tabs.${key}`)}<Icon name="chevron-right" className="cs-section-chevron" />
                      </Nav.Link>
                    </Nav.Item>
                  ))}
                </Nav>
                <div className="cs-section-detail">
                  <button type="button" className="btn btn-ghost btn-sm cs-section-back" onClick={() => setMobileView('list')}>
                    <Icon name="chevron-left" />{t('tabs.all')}
                  </button>
                  <Tab.Content>
                  <Tab.Pane eventKey="profile">
                    <AvatarSetting />
                    <div className="mb-3">
                        <label htmlFor="username" className="form-label">{t('general.name')}</label>
                        <input id="username" type="text" className={`form-control${validation.invalid('username') ? ' is-invalid' : ''}`}
                          placeholder={t('general.name')} value={updatedProfile.name || ''} onChange={(event) => setUpdatedProfile({
                          ...updatedProfile,
                          name: event.target.value
                        })} {...validation.fieldProps('username', 'nameHelpBlock')} />
                        <FieldError id={validation.errorId('username')}>{validation.messageFor('username')}</FieldError>
                        <Form.Text className="fw-light helper-text" id="nameHelpBlock" muted>
                          {t('general.name_help')}
                        </Form.Text>
                      </div>


                      <div className="mb-3">
                        <label htmlFor="dob" className="form-label">{t('general.dob')}</label>
                        <DateField id="dob" aria-describedby="dobHelpBlock" value={toDate(updatedProfile.date_of_birth)} max={new Date()}
                          onChange={(date) => setUpdatedProfile({
                            ...updatedProfile,
                            date_of_birth: date ? toApiDate(date) : null,
                          })} />
                        <Form.Text className="fw-light helper-text" id="dobHelpBlock" muted>
                          {t('general.dob_help')}
                        </Form.Text>
                      </div>

                  </Tab.Pane>
                  <Tab.Pane eventKey="social" mountOnEnter>
                    <RetirePrivacyTip />
                    {socialOn && <SocialPrivacySettings />}{/* BR-17: matching settings only while Community is on */}
                    <div className={socialOn ? 'mt-4' : undefined}><PrivacySettings /></div>
                    <div className="mt-4"><AiSettings /></div>
                  </Tab.Pane>
                  <Tab.Pane eventKey="account" mountOnEnter>
                      <div className="mb-3">
                        <label htmlFor="email" className="form-label">{t('general.email')}</label>
                        <input id="email" type="email" className="form-control" placeholder={t('general.email')} value={updatedProfile.email || ''} onChange={(event) => setUpdatedProfile({
                          ...updatedProfile,
                          email: event.target.value
                        })} />
                        <Form.Text className="fw-light helper-text" id="emailHelpBlock" muted>
                          {t('general.email_help')}
                        </Form.Text>
                        {profile.pending_email && (
                          <div className="d-flex flex-wrap align-items-center gap-2 mt-1" role="status">
                            <span>{t('general.email_pending', { email: profile.pending_email })}</span>
                            <Button size="sm" variant="ghost" onClick={cancelEmailChange}>{t('general.cancel_email_change')}</Button>
                          </div>
                        )}
                      </div>

                      <div className="mb-3">
                        <Form.Check // prettier-ignore
                          type="checkbox"
                          id="custom-switch"
                          className="mt-3"
                          checked={!!updatedProfile.subscribed_to_news}
                          label={t('general.news')}
                          onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            subscribed_to_news: event.target.checked
                          })}
                        />
                        <Form.Text className="fw-light helper-text" id="newsHelpBlock" muted>
                          {t('general.news_help')}
                        </Form.Text>
                    </div>
                    <AccountSecurity />
                    <StaffLinks />
                  </Tab.Pane>
                  <Tab.Pane eventKey="subscription" mountOnEnter>
                    <SubscriptionSettings />
                  </Tab.Pane>
                  <Tab.Pane eventKey="notifications" mountOnEnter>
                    <NotificationSettings />
                  </Tab.Pane>
                  <Tab.Pane eventKey="language" mountOnEnter>
                    <LanguageTab />
                  </Tab.Pane>
                  <Tab.Pane eventKey="appearance" mountOnEnter>
                    <AppearanceTab />
                  </Tab.Pane>
                  </Tab.Content>
                </div>
              </div>
              </Tab.Container>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="ghost" onClick={() => setOpenSettings(false)} disabled={loading}>{t('common:action.close')}</Button>
          {SAVED_TABS.has(section) && <AppButton variant="primary" className="cs-section-save" onClick={handleSave} loading={loading}>{t('common:action.save')}</AppButton>}
        </Modal.Footer>
      </Modal.Dialog>
      {reauthDialog}
    </DialogShell>
  )
}

export default Settings;