import { useAuth } from '../context/AuthContext';
import { useTranslation } from 'react-i18next';
import AccountSecurity from './AccountSecurity';
import PrivacySettings from './PrivacySettings';
import StaffLinks from './StaffLinks';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useState } from 'react';
import clone from 'lodash/clone';
import { ageRangeFor, toApiDate, toDate } from '../util/dates';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import DateField from './common/DateField';
import Form from 'react-bootstrap/Form';
import Tabs from 'react-bootstrap/Tabs';
import Tab from 'react-bootstrap/Tab';
import InputGroup from 'react-bootstrap/InputGroup';
import Tooltip from 'react-bootstrap/Tooltip';
import DialogShell from './common/DialogShell';
import { cancelPendingEmailAPICall } from '../util/api/user.api';
import Icon from './common/Icon';
import useReauth from './reauth/useReauth';
import { LANGUAGE_NAMES } from './LanguageSelector';
import { useLanguageSync } from './LanguageSync';
import { SELECTABLE_LANGUAGES, setLanguage } from '../i18n';
import { useTheme } from '../theme/ThemeContext';

// Only these fields are sent on save (FE-11); token, _id, source, dates are server-owned.
export const EDITABLE_FIELDS = ['name', 'email', 'date_of_birth', 'subscribed_to_news', 'gender', 'age_range', 'location'];

export function placeFromAddress(address = {}) {
  const place = address.city || address.town || address.village || address.municipality || address.county || address.state;
  return [place, address.country].filter(Boolean).join(', ');
}

/**
 * Settings tabs (I-05.16, plans/05 §5.6): each is a route, /settings/<tab>, so a tab can be linked to directly.
 * Older links keep working: general → profile, privacy → social, security → account.
 */
export const SETTINGS_TABS = ['profile', 'social', 'account', 'language', 'appearance'];
const TAB_ALIASES = { general: 'profile', privacy: 'social', security: 'account' };
const SAVED_TABS = new Set(['profile', 'social', 'account']);   // language and appearance apply at once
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
        <Form.Check key={lang} type="radio" name="settings-language" id={`settings-language-${lang}`} lang={lang}
          label={LANGUAGE_NAMES[lang] || lang} checked={current === lang}
          onChange={() => { setLanguage(lang); saveChoice(lang); }} />
      ))}
      <Form.Text className="fw-light helper-text" muted>{t('language_tab.help')}</Form.Text>
    </Form.Group>
  );
}

function AppearanceTab() {
  const { t } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { preference, setPreference, syncError } = useTheme();
  return (
    <Form.Group as="fieldset">
      <Form.Label as="legend" className="fs-6">{t('appearance.label')}</Form.Label>
      {THEMES.map(([value, icon]) => (
        <Form.Check key={value} type="radio" name="settings-theme" id={`settings-theme-${value}`}
          label={<><Icon name={icon} className="me-1" />{tc(`theme.${value}`)}</>} checked={preference === value}
          onChange={() => setPreference(value)} />
      ))}
      <Form.Text className="fw-light helper-text" muted>{t('appearance.help')}</Form.Text>
      {syncError && <div className="text-danger small" role="status">{tc('theme.sync_failed')}</div>}
    </Form.Group>
  );
}

function Settings ({setOpenSettings, tab, onTabChange}) {
  const { profile, updateProfile, setProfile } = useAuth();
  const { t } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [updatedProfile, setUpdatedProfile] = useState(clone(profile));
  // Routed (CanvasRoute passes `tab` from the URL) or local state when rendered on its own.
  const [localSection, setLocalSection] = useState('profile');
  const section = resolveSettingsTab(tab ?? localSection);
  const setSection = onTabChange || setLocalSection;
  const { guarded, reauthDialog } = useReauth();   // I-13.06: an email change needs a recent login

  const getAddressFromCoordinates = async (latitude, longitude) => {
    try {
      const response = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`);
      if (!response.ok) {
        throw new Error('Network response was not ok');
      }
      const data = await response.json();
      const location = placeFromAddress(data.address);
      if (!location) {
        throw new Error('No address found');
      }
      setUpdatedProfile((current) => ({ ...current, location }));
      setLoading(false);
    } catch (error) {
      setErrorMessage(t('social.location_not_found'));
      setLoading(false);
    }
  };

  const handleGetLocation = () => {
    if (navigator.geolocation) {
      setLoading(true);
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position.coords;
          getAddressFromCoordinates(latitude, longitude);
        },
        (error) => {
          setErrorMessage(error.message);
          setLoading(false);
        }
      );
    } else {
      setErrorMessage(t('social.location_unsupported'));
    }
  };

  const handleSave = () => {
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
    <DialogShell className="settings-modal" onClose={loading ? undefined : () => setOpenSettings(false)} labelledBy="settings-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
      {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">{tc('app.loading')}</span>
            </Spinner>
          </div>
        )}
        <Modal.Header closeButton={!loading} closeLabel={tc('action.close')} onHide={() => setOpenSettings(false)}>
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

              <Tabs
                id="settings-tabs"
                activeKey={section}
                onSelect={(selectedSection) => setSection(selectedSection)}
                className="mb-3 d-flex justify-content-center w-100"
                variant="pills"
                justify
                >
                  <Tab eventKey="profile" title={t('tabs.profile')}>
                    <div className="mb-3">
                        <label htmlFor="username" className="form-label">{t('general.name')}</label>
                        <input id="username" type="text" className="form-control" placeholder={t('general.name')} value={updatedProfile.name || ''} onChange={(event) => setUpdatedProfile({
                          ...updatedProfile,
                          name: event.target.value
                        })} />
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
                            // B-008: the age range follows from the date (kept as chosen when the date is cleared)
                            ...(date ? { age_range: ageRangeFor(date) } : {}),
                          })} />
                        <Form.Text className="fw-light helper-text" id="dobHelpBlock" muted>
                          {t('general.dob_help')}
                        </Form.Text>
                      </div>

                  </Tab>
                  <Tab className="text-justify" eventKey="social" title={t('tabs.social')}>
                    <Form.Group className="mb-3" controlId="genderSelector">
                      <Form.Label>{t('social.gender')}</Form.Label>
                      <Form.Select value={updatedProfile.gender || ""} onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            gender: event.target.value
                          })}
                      >
                        <option value="">{t('social.gender_placeholder')}</option>
                        <option value="male">{t('social.gender_options.male')}</option>
                        <option value="female">{t('social.gender_options.female')}</option>
                        <option value="other">{t('social.gender_options.other')}</option>
                        <option value="preferNotToSay">{t('social.gender_options.prefer_not_to_say')}</option>
                      </Form.Select>
                      <Form.Text className="fw-light helper-text" id="genderHelpBlock" muted>
                          {t('social.gender_help')}
                      </Form.Text>
                    </Form.Group>
                    <InputGroup className="mb-3">
                        <Form.Control
                          placeholder={t('social.location_placeholder')}
                          aria-label={t('social.location')}
                          value={updatedProfile.location || ''}
                          onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            location: event.target.value
                          })}
                        />
                      <InputGroup.Text>
                        <OverlayTrigger delay={250} overlay={<Tooltip id="locate_me_tt">{t('social.locate')}</Tooltip>}>
                          <Button variant="light" size="sm" onClick={handleGetLocation} disabled={loading} aria-label={t('social.locate_label')} title={t('social.locate_label')}>
                            <Icon name="location" />
                          </Button>
                        </OverlayTrigger>
                      </InputGroup.Text>
                      <Form.Text className="fw-light helper-text" id="locationHelpBlock" muted>
                          {t('social.location_help')}
                      </Form.Text>
                    </InputGroup>
                      <Form.Group controlId="ageRangeSelect">
                        <Form.Label>{t('social.age_range')}</Form.Label>
                        <Form.Select value={updatedProfile.age_range || ""} disabled={Boolean(updatedProfile.date_of_birth)}
                          aria-describedby={updatedProfile.date_of_birth ? "ageRangeHelpBlock" : undefined} onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            age_range: event.target.value
                          })}>
                          <option value="">{t('social.age_range_placeholder')}</option>
                          <option value="0-17">0-17</option>
                          <option value="18-24">18-24</option>
                          <option value="25-34">25-34</option>
                          <option value="35-44">35-44</option>
                          <option value="45-54">45-54</option>
                          <option value="55-64">55-64</option>
                          <option value="65+">65+</option>
                        </Form.Select>
                        {updatedProfile.date_of_birth && (
                          <Form.Text className="fw-light helper-text" id="ageRangeHelpBlock" muted>{t('social.age_range_from_dob')}</Form.Text>
                        )}
                      </Form.Group>
                    <div className="mt-4"><PrivacySettings /></div>
                  </Tab>
                  <Tab eventKey="account" title={t('tabs.account')} mountOnEnter>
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
                            <Button size="sm" variant="outline-secondary" onClick={cancelEmailChange}>{t('general.cancel_email_change')}</Button>
                          </div>
                        )}
                      </div>

                      <div className="mb-3">
                        <Form.Check // prettier-ignore
                          type="switch"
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
                  </Tab>
                  <Tab eventKey="language" title={t('tabs.language')} mountOnEnter>
                    <LanguageTab />
                  </Tab>
                  <Tab eventKey="appearance" title={t('tabs.appearance')} mountOnEnter>
                    <AppearanceTab />
                  </Tab>
              </Tabs>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setOpenSettings(false)} disabled={loading}>{tc('action.close')}</Button>
          {SAVED_TABS.has(section) && <Button variant="primary" onClick={handleSave} disabled={loading}>{tc('action.save')}</Button>}
        </Modal.Footer>
      </Modal.Dialog>
      {reauthDialog}
    </DialogShell>
  )
}

export default Settings;