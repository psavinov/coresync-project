import React, { useEffect, useRef, useState } from 'react';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import DialogShell from './common/DialogShell';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { forgotPasswordAPICall, resetPasswordAPICall } from '../util/api/user.api';

export const RESET_PATH = '/reset-password';
export const FORGOT_PATH = '/forgot-password';
const MIN_PASSWORD_LENGTH = 8;

/** "Forgot your password?" form: always shows the same neutral message (plans/11 I-05.06). */
export function ForgotPasswordForm({ onBack }) {
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle');   // idle | sending | sent | error
  const [message, setMessage] = useState('');
  // Shown inside an already-open dialog, so the dialog's own initial focus doesn't reach it.
  const emailRef = useRef(null);
  useEffect(() => { emailRef.current?.focus(); }, []);

  const submit = (event) => {
    event?.preventDefault();
    if (!email.trim()) return;
    setState('sending');
    forgotPasswordAPICall(email.trim(),
      (data) => { setState('sent'); setMessage(data?.message || ''); },
      (error) => { setState('error'); setMessage(error?.message || 'Please try again later.'); });
  };

  if (state === 'sent') {
    return (
      <div className="text-center">
        <Alert variant="success" role="status">{message || 'If an account exists for this email, we sent a link to reset the password.'}</Alert>
        {onBack && <Button variant="link" onClick={onBack}>Back to log in</Button>}
      </div>
    );
  }
  return (
    <form onSubmit={submit} noValidate>
      <p>Enter your email and we'll send you a link to choose a new password.</p>
      {state === 'error' && <Alert variant="danger" role="alert">{message}</Alert>}
      <label htmlFor="forgot-email" className="form-label">Email</label>
      <input id="forgot-email" ref={emailRef} type="email" autoComplete="email" className="form-control my-2" value={email}
        onChange={(event) => setEmail(event.target.value)} />
      <div className="d-flex justify-content-between mt-3">
        {onBack && <Button variant="link" onClick={onBack}>Back to log in</Button>}
        <Button type="submit" variant="primary" disabled={state === 'sending' || !email.trim()}>
          {state === 'sending' ? 'Sending…' : 'Send link'}
        </Button>
      </div>
    </form>
  );
}

function ResetPasswordForm({ resetToken, onDone }) {
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [state, setState] = useState('idle');
  const [message, setMessage] = useState('');

  const submit = (event) => {
    event?.preventDefault();
    if (password.length < MIN_PASSWORD_LENGTH) { setState('error'); setMessage(`Password must be at least ${MIN_PASSWORD_LENGTH} characters.`); return; }
    if (password !== confirm) { setState('error'); setMessage('Passwords do not match.'); return; }
    setState('saving');
    resetPasswordAPICall(resetToken, password,
      () => setState('done'),
      (error) => { setState('error'); setMessage(error?.message || 'Please try again later.'); });
  };

  if (state === 'done') {
    return (
      <div className="text-center">
        <Alert variant="success" role="status">Your password was changed. Log in with your new password.</Alert>
        <Button variant="primary" onClick={onDone}>OK</Button>
      </div>
    );
  }
  return (
    <form onSubmit={submit} noValidate>
      {state === 'error' && <Alert variant="danger" role="alert">{message}</Alert>}
      <label htmlFor="new-password" className="form-label">New password</label>
      <input id="new-password" type="password" autoComplete="new-password" className="form-control my-2"
        aria-describedby="password-strength" value={password} onChange={(event) => setPassword(event.target.value)} data-autofocus />
      <PasswordStrengthMeter password={password} />
      <label htmlFor="confirm-new-password" className="form-label">Confirm new password</label>
      <input id="confirm-new-password" type="password" autoComplete="new-password" className="form-control my-2"
        value={confirm} onChange={(event) => setConfirm(event.target.value)} />
      <div className="d-flex justify-content-end mt-3">
        <Button type="submit" variant="primary" disabled={state === 'saving'}>
          {state === 'saving' ? 'Saving…' : 'Save new password'}
        </Button>
      </div>
    </form>
  );
}

/** Handles /reset-password?token=… and /forgot-password links from emails (until the router, I-04.01). */
export function PasswordResetLanding() {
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
  const title = mode.kind === 'reset' ? 'Choose a new password' : 'Reset your password';
  return (
    <DialogShell onClose={close} labelledBy="reset-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton onHide={close}>
          <Modal.Title as="h2" id="reset-title" className="h4">{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {mode.kind === 'reset' ? <ResetPasswordForm resetToken={mode.token} onDone={close} /> : <ForgotPasswordForm />}
        </Modal.Body>
      </Modal.Dialog>
    </DialogShell>
  );
}
