import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Modal from 'react-bootstrap/Modal';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from '../context/AuthContext';
import Alert from 'react-bootstrap/Alert';
import { GoogleLogin } from "@react-oauth/google";
import WithGoogle from "./common/WithGoogle";
import { isCancelled, passkeysSupported } from '../util/webauthn';
import { Row } from 'react-bootstrap';
import DialogShell from './common/DialogShell';
import { clickable } from '../util/a11y';
import { ForgotPasswordForm } from './PasswordReset';
import Icon from './common/Icon';
import DismissibleError from './common/DismissibleError';
import { useTheme } from '../theme/ThemeContext';

function Login ({setOpenLogin}) {
  // Google renders its own button: dark variant in dark mode, re-mounted when the theme changes (I-09.22).
  const googleTheme = useTheme().resolved === 'dark' ? 'filled_black' : 'outline';
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [forgot, setForgot] = useState(false);
  const [mfa, setMfa] = useState(null);            // I-13.04: {token} while the second step is asked
  const [code, setCode] = useState('');
  const [useRecovery, setUseRecovery] = useState(false);
  // I-05.22: off by default, so a shared computer forgets the login when the browser closes. Applies to every method;
  // the two-step code keeps the first step's choice (it travels in the server's mfa_token).
  const [remember, setRemember] = useState(false);
  // `settings` too: the MFA step's texts live there, and Suspense only waits for the namespaces listed here (B-034).
  const { t } = useTranslation(['auth', 'settings']);

  const { login, loginWithGoogle, completeMfaLogin, loginWithPasskey } = useAuth();
  const canUsePasskey = passkeysSupported();

  // I-13.20: discoverable passkey: no email needed; closing the browser dialog is not an error.
  const handlePasskey = () => {
    setLoading(true);
    setErrorMessage('');
    loginWithPasskey(onLoggedIn, (error) => {
      setLoading(false);
      if (!isCancelled(error)) setErrorMessage(error?.message || t('login.passkey_failed'));
    }, { remember });
  };

  // A login answer is either a session (done) or `{mfa_required, mfa_token}` (ask for the code).
  const onLoggedIn = (data) => {
    setLoading(false);
    if (data?.mfa_required) {
      setMfa({ token: data.mfa_token });
      setErrorMessage('');
      return;
    }
    setOpenLogin(false);
  };

  const submitCode = (event) => {
    event?.preventDefault?.();
    if (!code.trim()) return;
    setLoading(true);
    completeMfaLogin(mfa.token, useRecovery ? { recovery_code: code.trim() } : { code: code.trim() }, onLoggedIn,
      (error) => {
        setLoading(false);
        setCode('');
        if (error?.code === 'MFA_EXPIRED') setMfa(null);
        setErrorMessage(error?.message || t('login.failed'));
      });
  };

  const handleLogin = (event) => {
    event?.preventDefault?.();
    if (!email.trim() || !password) {
      setErrorMessage(t('login.missing_fields'));
      return;
    }
    setLoading(true);

    login(email.trim(), password, onLoggedIn, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || t('login.failed'));
    }, { remember });
  };

  const close = () => setOpenLogin(false);
  // B-033: which step is on screen; the forms unmount while a request runs, so `loading` is a step too.
  let step = 'login';
  if (loading) step = 'loading';
  else if (forgot) step = 'forgot';
  else if (mfa) step = useRecovery ? 'mfa-recovery' : 'mfa';

  return (
    <DialogShell className="login-modal" onClose={loading ? undefined : close} labelledBy="login-title" focusKey={step}>
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton={!loading} closeLabel={t('common:action.close')} onHide={close}>
          <Modal.Title as="h2" id="login-title" className="h4">{t('login.title')}</Modal.Title>
        </Modal.Header>
        <Modal.Body className="d-flex justify-content-center">
          {forgot && <ForgotPasswordForm onBack={() => setForgot(false)} />}
          {!loading && !forgot && mfa && (
            <form onSubmit={submitCode} noValidate className="w-100" aria-labelledby="mfa-step-title">
              <h3 id="mfa-step-title" className="h5">{t('mfa.login_title', { ns: 'settings' })}</h3>
              <p>{useRecovery ? t('mfa.login_body_recovery', { ns: 'settings' }) : t('mfa.login_body', { ns: 'settings' })}</p>
              {errorMessage && <Alert variant="danger" role="alert">{errorMessage}</Alert>}
              <label htmlFor="login-mfa-code" className="form-label mb-0">{useRecovery ? t('mfa.recovery_code', { ns: 'settings' }) : t('mfa.code', { ns: 'settings' })}</label>
              <input id="login-mfa-code" data-autofocus type="text" inputMode={useRecovery ? 'text' : 'numeric'}
                autoComplete="one-time-code" className="form-control my-2" value={code} onChange={(e) => setCode(e.target.value)} />
              <Button variant="link" size="sm" className="px-0" onClick={() => { setUseRecovery(!useRecovery); setCode(''); }}>
                {useRecovery ? t('mfa.use_app', { ns: 'settings' }) : t('mfa.use_recovery', { ns: 'settings' })}
              </Button>
              <button type="submit" hidden aria-hidden="true" tabIndex={-1} />
            </form>
          )}
          {!loading && !forgot && !mfa && (
            <form onSubmit={handleLogin} noValidate>
              <div className="text-center my-1 pb-3">
                <span>{t('login.no_account')}</span> <span className="btn-link" {...clickable(() => setOpenLogin(false, true))}>{t('login.sign_up_link')}</span>
              </div>
              {errorMessage && <DismissibleError message={errorMessage} onClose={() => setErrorMessage('')} />}
              <label htmlFor="login-email" className="form-label mb-0">{t('login.email')}</label>
              <input id="login-email" data-autofocus type="email" autoComplete="email" className="form-control my-2 login-control" placeholder={t('login.email')} value={email} onChange={(event) => setEmail(event.target.value)} />
              <label htmlFor="login-password" className="form-label mb-0 mt-2">{t('login.password')}</label>
              <input id="login-password" type="password" autoComplete="current-password" className="form-control my-2 login-control" placeholder={t('login.password')} value={password} onChange={(event) => setPassword(event.target.value)} />
              <div className="d-flex justify-content-between align-items-center gap-2 flex-wrap">
                <Form.Check type="checkbox" id="login-remember" className="small mb-0" label={t('login.remember')}
                  checked={remember} onChange={(event) => setRemember(event.target.checked)}
                  aria-describedby="login-remember-help" />
                <span className="btn-link small ms-auto" {...clickable(() => setForgot(true))}>{t('login.forgot')}</span>
              </div>
              <p id="login-remember-help" className="small text-muted mb-0">{t('login.remember_help')}</p>
              <button type="submit" hidden aria-hidden="true" tabIndex={-1} />

              {canUsePasskey && (
                <Button variant="secondary" className="w-100 mt-3" disabled={loading} onClick={handlePasskey}>
                  <Icon name="key" className="me-2" />{t('login.passkey')}
                </Button>
              )}
              <Row className="mt-4 d-flex social-login">
                <WithGoogle>
                <GoogleLogin
                  key={googleTheme}
                  theme={googleTheme}
                  onSuccess={(credentialResponse) => {
                    setLoading(true);
                    loginWithGoogle(
                      credentialResponse,
                      onLoggedIn,
                      (error) => {
                        setLoading(false);
                        setErrorMessage(error?.message || t('login.google_failed'));
                      },
                      { remember });
                  }}
                  onError={() =>
                    setErrorMessage(t('login.google_failed'))
                  }
                />
                </WithGoogle>
              </Row>
            </form>
          )}

          {loading && (
            <Spinner animation="border" role="status" className="my-4 pt-1">
              <span className="visually-hidden">{t('login.busy')}</span>
            </Spinner>
          )}
        </Modal.Body>
        {!forgot && (
        <Modal.Footer>
          <Button variant="ghost" onClick={close} disabled={loading}>{t('common:action.close')}</Button>
          <Button variant="primary" onClick={mfa ? submitCode : handleLogin} disabled={loading || (mfa && !code.trim())}>
            {mfa ? t('mfa.login_submit', { ns: 'settings' }) : t('login.submit')}
          </Button>
        </Modal.Footer>
        )}
      </Modal.Dialog>
    </DialogShell>
  )
}

export default Login;
