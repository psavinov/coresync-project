import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import DialogShell, { useStepFocus } from './common/DialogShell';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { forgotPasswordAPICall, resetPasswordAPICall } from '../util/api/user.api';

export const RESET_PATH = '/reset-password';
export const FORGOT_PATH = '/forgot-password';
const MIN_PASSWORD_LENGTH = 8;

/** "Forgot your password?" form: always shows the same neutral message (plans/11 I-05.06). */
export function ForgotPasswordForm({ onBack }) {
  const { t } = useTranslation('auth');
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle');   // idle | sending | sent | error
  const [message, setMessage] = useState('');
  // B-033: the email field on open (dialog / login step), again after an error; the Back button once sent.
  const stepRef = useStepFocus(state === 'sending' ? null : state);

  const submit = (event) => {
    event?.preventDefault();
    if (!email.trim()) return;
    setState('sending');
    forgotPasswordAPICall(email.trim(),
      (data) => { setState('sent'); setMessage(data?.message || ''); },
      (error) => { setState('error'); setMessage(error?.message || t('forgot.failed')); });
  };

  if (state === 'sent') {
    return (
      <div className="text-center" ref={stepRef}>
        <Alert variant="success" role="status">{message || t('forgot.sent')}</Alert>
        {onBack && <Button variant="link" onClick={onBack} data-autofocus>{t('forgot.back')}</Button>}
      </div>
    );
  }
  return (
    <form onSubmit={submit} noValidate ref={stepRef}>
      <p>{t('forgot.intro')}</p>
      {state === 'error' && <Alert variant="danger" role="alert">{message}</Alert>}
      <label htmlFor="forgot-email" className="form-label">{t('forgot.email')}</label>
      <input id="forgot-email" data-autofocus type="email" autoComplete="email" className="form-control my-2" value={email}
        onChange={(event) => setEmail(event.target.value)} />
      <div className="d-flex justify-content-between mt-3">
        {onBack && <Button variant="link" onClick={onBack}>{t('forgot.back')}</Button>}
        <Button type="submit" variant="primary" disabled={state === 'sending' || !email.trim()}>
          {state === 'sending' ? t('forgot.sending') : t('forgot.submit')}
        </Button>
      </div>
    </form>
  );
}

function ResetPasswordForm({ resetToken, onDone }) {
  const { t } = useTranslation('auth');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [state, setState] = useState('idle');
  const [message, setMessage] = useState('');
  const stepRef = useStepFocus(state === 'saving' ? null : state);   // B-033: password field after an error, OK when done

  const submit = (event) => {
    event?.preventDefault();
    if (password.length < MIN_PASSWORD_LENGTH) { setState('error'); setMessage(t('validation.password_min', { min: MIN_PASSWORD_LENGTH })); return; }
    if (password !== confirm) { setState('error'); setMessage(t('validation.password_mismatch')); return; }
    setState('saving');
    resetPasswordAPICall(resetToken, password,
      () => setState('done'),
      (error) => { setState('error'); setMessage(error?.message || t('reset.failed')); });
  };

  if (state === 'done') {
    return (
      <div className="text-center" ref={stepRef}>
        <Alert variant="success" role="status">{t('reset.done')}</Alert>
        <Button variant="primary" onClick={onDone} data-autofocus>{t('common:action.ok')}</Button>
      </div>
    );
  }
  return (
    <form onSubmit={submit} noValidate ref={stepRef}>
      {state === 'error' && <Alert variant="danger" role="alert">{message}</Alert>}
      <label htmlFor="new-password" className="form-label">{t('reset.password')}</label>
      <input id="new-password" type="password" autoComplete="new-password" className="form-control my-2"
        aria-describedby="password-strength" value={password} onChange={(event) => setPassword(event.target.value)} data-autofocus />
      <PasswordStrengthMeter password={password} />
      <label htmlFor="confirm-new-password" className="form-label">{t('reset.password_confirm')}</label>
      <input id="confirm-new-password" type="password" autoComplete="new-password" className="form-control my-2"
        value={confirm} onChange={(event) => setConfirm(event.target.value)} />
      <div className="d-flex justify-content-end mt-3">
        <Button type="submit" variant="primary" disabled={state === 'saving'}>
          {state === 'saving' ? t('reset.saving') : t('reset.submit')}
        </Button>
      </div>
    </form>
  );
}

/** Handles /reset-password?token=… and /forgot-password links from emails (until the router, I-04.01). */
export function PasswordResetLanding() {
  const { t } = useTranslation('auth');
  const [mode, setMode] = useState(null);       // null | { kind: 'reset', token } | { kind: 'forgot' }
  const handled = useRef(false);

  useEffect(() => {
    if (handled.current) return;
    const { pathname, search } = window.location;
    if (pathname === RESET_PATH) {
      handled.current = true;
      setMode({ kind: 'reset', token: new URLSearchParams(search).get('token') || '' });
      window.history.replaceState(null, '', '/');
    } else if (pathname === FORGOT_PATH) {
      handled.current = true;
      setMode({ kind: 'forgot' });
      window.history.replaceState(null, '', '/');
    }
  }, []);

  if (!mode) return null;
  const close = () => setMode(null);
  const title = mode.kind === 'reset' ? t('reset.subtitle') : t('reset.title');
  return (
    <DialogShell onClose={close} labelledBy="reset-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton closeLabel={t('common:action.close')} onHide={close}>
          <Modal.Title as="h2" id="reset-title" className="h4">{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {mode.kind === 'reset' ? <ResetPasswordForm resetToken={mode.token} onDone={close} /> : <ForgotPasswordForm />}
        </Modal.Body>
      </Modal.Dialog>
    </DialogShell>
  );
}
