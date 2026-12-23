import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../context/AuthContext';
import PauseEverything from '../canvas/PauseEverything';
import PushSettings from './PushSettings';
import { getNotificationPreferencesAPICall, updateNotificationPreferencesAPICall } from '../util/api/inbox.api';

/** The types a user can tune, in display order (backend notifications/model.py TYPES). */
export const NOTIFICATION_TYPES = ['reminder.due', 'report.ready', 'insight.new', 'invite.received', 'invite.accepted',
  'message.received', 'system.notice', 'security.alert'];
export const EMAIL_MODES = ['off', 'instant', 'daily', 'weekly'];
const LOCKED = 'security.alert';          // always in the app and by email at once (account safety)
const DEFAULT_QUIET = { start: '22:00', end: '07:00' };
const DEFAULT_MORNING = '08:00';
const QUIET_EDGES = ['start', 'end'];
const key = (type) => type.replace('.', '_');

/**
 * Settings › Notifications (B-068, I-08.05): per type "In the app" and "Email" (off / at once / daily / weekly
 * digest), quiet hours and the morning summary, over `GET/PATCH /users/:id/notification-preferences`. Each change
 * is saved at once, like the other save-as-you-go tabs. Email stays off by default: the user opts in here.
 * Browser notifications (I-11.15): a switch for this browser and a "Browser" column, when the server has a key.
 */
export default function NotificationSettings() {
  const { t } = useTranslation('settings');
  const { profile } = useAuth();
  const [prefs, setPrefs] = useState(null);
  const [push, setPush] = useState(false);
  const onPush = useCallback((available) => setPush(available), []);
  const [state, setState] = useState({ saving: false, saved: false, error: null });

  useEffect(() => {
    getNotificationPreferencesAPICall(profile._id, profile.token, setPrefs,
      (error) => setState({ saving: false, saved: false, error: error?.message || t('notifications.load_failed') }));
  }, [profile._id, profile.token, t]);

  const save = (patch, optimistic) => {
    const before = prefs;
    setPrefs(optimistic);
    setState({ saving: true, saved: false, error: null });
    updateNotificationPreferencesAPICall(profile._id, profile.token, patch, (saved) => {
      setPrefs(saved);
      setState({ saving: false, saved: true, error: null });
    }, (error) => {
      setPrefs(before);
      setState({ saving: false, saved: false, error: error?.message || t('privacy.save_failed') });
    });
  };
  const setChannel = (type, channel, value) => save({ types: { [type]: { [channel]: value } } },
    { ...prefs, types: { ...prefs.types, [type]: { ...prefs.types[type], [channel]: value } } });
  const setQuiet = (quiet) => save({ quiet_hours: quiet }, { ...prefs, quiet_hours: quiet });
  const setMorning = (time) => save({ morning_summary: time }, { ...prefs, morning_summary: time });

  if (!prefs) {
    return state.error ? <Alert variant="danger">{state.error}</Alert>
      : <p role="status" className="text-muted">{t('notifications.loading')}</p>;
  }
  const quiet = prefs.quiet_hours;
  return (
    <div>
      <p className="small text-muted">{t('notifications.intro')}</p>
      <PushSettings onAvailable={onPush} />
      <div className="table-responsive">
        <table className="table table-sm align-middle">
          <caption className="visually-hidden">{t('notifications.table_caption')}</caption>
          <thead>
            <tr>
              <th scope="col">{t('notifications.type')}</th>
              <th scope="col" className="text-center">{t('notifications.in_app')}</th>
              {push && <th scope="col" className="text-center">{t('notifications.browser')}</th>}
              <th scope="col">{t('notifications.email')}</th>
            </tr>
          </thead>
          <tbody>
            {NOTIFICATION_TYPES.map((type) => {
              const name = t(`notifications.types.${key(type)}`);
              const locked = type === LOCKED;
              const channels = prefs.types[type] || {};
              return (
                <tr key={type}>
                  <th scope="row" className="fw-normal">
                    {name}
                    {locked && <div className="small text-muted">{t('notifications.locked')}</div>}
                  </th>
                  <td className="text-center">
                    <Form.Check type="switch" id={`notif-${key(type)}-in_app`} className="d-inline-block"
                      aria-label={t('notifications.in_app_label', { name })} checked={!!channels.in_app}
                      disabled={locked || state.saving} onChange={(e) => setChannel(type, 'in_app', e.target.checked)} />
                  </td>
                  {push && (
                    <td className="text-center">
                      <Form.Check type="switch" id={`notif-${key(type)}-push`} className="d-inline-block"
                        aria-label={t('notifications.browser_label', { name })} checked={!!channels.push}
                        disabled={state.saving} onChange={(e) => setChannel(type, 'push', e.target.checked)} />
                    </td>
                  )}
                  <td>
                    <Form.Select size="sm" id={`notif-${key(type)}-email`} aria-label={t('notifications.email_label', { name })}
                      value={locked ? 'instant' : channels.email || 'off'} disabled={locked || state.saving}
                      onChange={(e) => setChannel(type, 'email', e.target.value)}>
                      {EMAIL_MODES.map((mode) => <option key={mode} value={mode}>{t(`notifications.email_modes.${mode}`)}</option>)}
                    </Form.Select>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <Form.Check type="switch" id="notif-quiet" className="mt-3" label={t('notifications.quiet')} checked={!!quiet}
        disabled={state.saving} aria-describedby="notif-quiet-help"
        onChange={(e) => setQuiet(e.target.checked ? DEFAULT_QUIET : null)} />
      <Form.Text id="notif-quiet-help" className="fw-light helper-text" muted>{t('notifications.quiet_help')}</Form.Text>
      {quiet && (
        <div className="d-flex flex-wrap gap-3 mt-2">
          {QUIET_EDGES.map((edge) => (
            <Form.Group key={edge} controlId={`notif-quiet-${edge}`}>
              <Form.Label className="small mb-0">{t(`notifications.quiet_${edge}`)}</Form.Label>
              <Form.Control type="time" size="sm" defaultValue={quiet[edge]} key={quiet[edge]}
                onBlur={(e) => {
                  const value = e.target.value;
                  const next = { ...quiet, [edge]: value };
                  if (value && value !== quiet[edge] && next.start !== next.end) setQuiet(next);
                }} />
            </Form.Group>
          ))}
        </div>
      )}

      <Form.Check type="switch" id="notif-morning" className="mt-4" label={t('notifications.morning')}
        checked={!!prefs.morning_summary} disabled={state.saving} aria-describedby="notif-morning-help"
        onChange={(e) => setMorning(e.target.checked ? DEFAULT_MORNING : null)} />
      <Form.Text id="notif-morning-help" className="fw-light helper-text" muted>{t('notifications.morning_help')}</Form.Text>
      {prefs.morning_summary && (
        <Form.Group controlId="notif-morning-time" className="mt-2">
          <Form.Label className="small mb-0">{t('notifications.morning_time')}</Form.Label>
          <Form.Control type="time" size="sm" style={{ maxWidth: '9rem' }} defaultValue={prefs.morning_summary}
            key={prefs.morning_summary}
            onBlur={(e) => { if (e.target.value && e.target.value !== prefs.morning_summary) setMorning(e.target.value); }} />
        </Form.Group>
      )}

      {state.error && <Alert variant="danger" className="mt-3 mb-0">{state.error}</Alert>}
      {state.saved && <div role="status" className="mt-3 small text-success">{t('privacy.saved')}</div>}

      <PauseEverything />
    </div>
  );
}
