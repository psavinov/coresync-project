import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import ListGroup from 'react-bootstrap/ListGroup';
import Modal from 'react-bootstrap/Modal';
import DialogShell from './common/DialogShell';
import { useAuth } from '../context/AuthContext';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { changePasswordAPICall, deleteAccountAPICall, getSessionsAPICall, revokeSessionAPICall } from '../util/api/user.api';
import { toUserMessage } from '../util/api/errorMessages';
import { formatDisplayDate } from '../util/dates';

/** Settings › Security: change password (I-05.07) and active sessions (I-05.08). */
export function ChangePasswordForm() {
  const { t } = useTranslation('settings');
  const { profile, setProfile } = useAuth();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [state, setState] = useState({ status: 'idle', message: '' });

  const submit = (event) => {
    event?.preventDefault();
    if (next !== confirm) { setState({ status: 'error', message: t('security.password_mismatch') }); return; }
    setState({ status: 'saving', message: '' });
    changePasswordAPICall(profile._id, profile.token, current, next,
      (data) => {
        setProfile(data);
        setCurrent(''); setNext(''); setConfirm('');
        setState({ status: 'done', message: t('security.password_changed') });
      },
      (error) => setState({ status: 'error', message: error?.message || t('security.failed') }));
  };

  return (
    <form onSubmit={submit} noValidate aria-labelledby="change-password-title">
      <h3 id="change-password-title" className="h6 mt-2">{t('security.change_password')}</h3>
      {state.status === 'done' && <Alert variant="success" role="status">{state.message}</Alert>}
      {state.status === 'error' && <Alert variant="danger" role="alert">{state.message}</Alert>}
      <label htmlFor="current-password" className="form-label">{t('security.current_password')}</label>
      <input id="current-password" type="password" autoComplete="current-password" className="form-control my-1"
        value={current} onChange={(e) => setCurrent(e.target.value)} />
      <label htmlFor="change-new-password" className="form-label mt-2">{t('security.new_password')}</label>
      <input id="change-new-password" type="password" autoComplete="new-password" className="form-control my-1"
        aria-describedby="password-strength" value={next} onChange={(e) => setNext(e.target.value)} />
      <PasswordStrengthMeter password={next} userInputs={[profile?.name, profile?.email]} />
      <label htmlFor="change-confirm-password" className="form-label">{t('security.confirm_password')}</label>
      <input id="change-confirm-password" type="password" autoComplete="new-password" className="form-control my-1"
        value={confirm} onChange={(e) => setConfirm(e.target.value)} />
      <div className="d-flex justify-content-end mt-2">
        <Button type="submit" size="sm" disabled={state.status === 'saving' || !current || !next}>
          {state.status === 'saving' ? t('security.saving') : t('security.change_password')}
        </Button>
      </div>
    </form>
  );
}

function describeAgent(userAgent, t) {
  if (!userAgent) return t('security.unknown_device');
  const browser = /Edg\//.test(userAgent) ? 'Edge' : /Firefox\//.test(userAgent) ? 'Firefox'
    : /Chrome\//.test(userAgent) ? 'Chrome' : /Safari\//.test(userAgent) ? 'Safari' : null;
  const os = /iPhone|iPad/.test(userAgent) ? 'iOS' : /Android/.test(userAgent) ? 'Android'
    : /Mac OS X|Macintosh/.test(userAgent) ? 'macOS' : /Windows/.test(userAgent) ? 'Windows' : /Linux/.test(userAgent) ? 'Linux' : null;
  return browser && os ? t('security.device_on', { browser, os }) : (browser || os || userAgent.slice(0, 40));
}

export function SessionsList() {
  const { t } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { profile, logout } = useAuth();
  const userId = profile?._id;
  const token = profile?.token;
  const [sessions, setSessions] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    if (!userId) return;
    getSessionsAPICall(userId, token, setSessions, (e) => setError(e?.message || t('security.sessions_failed')));
  }, [userId, token, t]);

  useEffect(() => { load(); }, [load]);

  const revoke = (session) => {
    revokeSessionAPICall(userId, token, session.id,
      (data) => { if (data?.current) logout(); else load(); },
      (e) => setError(e?.message || t('security.log_out_failed')));
  };

  return (
    <section aria-labelledby="sessions-title" className="mt-4">
      <h3 id="sessions-title" className="h6">{t('security.sessions')}</h3>
      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {sessions === null && !error && <p>{tc('app.loading')}</p>}
      {sessions && (
        <ListGroup>
          {sessions.map((s) => (
            <ListGroup.Item key={s.id} className="d-flex justify-content-between align-items-center">
              <span>
                <strong>{describeAgent(s.user_agent, t)}</strong>
                {s.current && <span className="badge bg-success ms-2">{t('security.this_device')}</span>}
                <br />
                <small className="text-muted">{t('security.last_active', { date: formatDisplayDate(s.last_used_at) })}</small>
              </span>
              <Button size="sm" variant="outline-danger" onClick={() => revoke(s)}>
                {t('security.log_out')}
              </Button>
            </ListGroup.Item>
          ))}
        </ListGroup>
      )}
    </section>
  );
}

/** Settings › Security › Delete account (I-05.09): a confirm dialog that re-authenticates, then erases everything. */
export function DeleteAccount() {
  const { t } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { profile, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [secret, setSecret] = useState('');
  const [state, setState] = useState({ status: 'idle', message: '' });
  const usesPassword = profile?.has_password !== false;

  const close = () => { if (state.status !== 'deleting') { setOpen(false); setSecret(''); setState({ status: 'idle', message: '' }); } };
  const submit = (event) => {
    event?.preventDefault();
    setState({ status: 'deleting', message: '' });
    const confirmation = usesPassword ? { password: secret } : { confirm_email: secret };
    deleteAccountAPICall(profile._id, profile.token, confirmation,
      () => logout(),
      (error) => setState({ status: 'error', message: toUserMessage(error, t('security.failed')) }));
  };

  return (
    <section aria-labelledby="delete-account-title" className="mt-4">
      <h3 id="delete-account-title" className="h6">{t('security.delete_account')}</h3>
      <p className="mb-2">{t('security.delete_account_info')}</p>
      <Button size="sm" variant="outline-danger" onClick={() => setOpen(true)}>{t('security.delete_account')}</Button>
      {open && (
        <DialogShell onClose={close} labelledBy="delete-account-dialog-title">
          <Modal.Dialog centered={true} fullscreen="sm-down">
            <form onSubmit={submit} noValidate>
              <Modal.Header closeButton closeLabel={tc('action.close')} onHide={close}>
                <Modal.Title as="h2" id="delete-account-dialog-title" className="h4">{t('security.delete_confirm_title')}</Modal.Title>
              </Modal.Header>
              <Modal.Body>
                <p>{t('security.delete_confirm_body')}</p>
                {state.status === 'error' && <Alert variant="danger" role="alert">{state.message}</Alert>}
                <label htmlFor="delete-account-secret" className="form-label">
                  {usesPassword ? t('security.current_password') : t('security.delete_type_email', { email: profile?.email })}
                </label>
                <input id="delete-account-secret" data-autofocus type={usesPassword ? 'password' : 'email'}
                  autoComplete={usesPassword ? 'current-password' : 'off'} className="form-control"
                  value={secret} onChange={(e) => setSecret(e.target.value)} />
              </Modal.Body>
              <Modal.Footer>
                <Button variant="secondary" onClick={close} disabled={state.status === 'deleting'}>{tc('action.cancel')}</Button>
                <Button type="submit" variant="danger" disabled={state.status === 'deleting' || !secret}>
                  {state.status === 'deleting' ? t('security.deleting') : t('security.delete_forever')}
                </Button>
              </Modal.Footer>
            </form>
          </Modal.Dialog>
        </DialogShell>
      )}
    </section>
  );
}

export default function AccountSecurity() {
  return (
    <div>
      <ChangePasswordForm />
      <SessionsList />
      <DeleteAccount />
    </div>
  );
}
