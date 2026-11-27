import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from '../context/AuthContext';
import Alert from 'react-bootstrap/Alert';
import { GoogleLogin } from "@react-oauth/google";
import WithGoogle from "./common/WithGoogle";
import { Row } from 'react-bootstrap';
import DialogShell from './common/DialogShell';
import { clickable } from '../util/a11y';
import { ForgotPasswordForm } from './PasswordReset';
import Icon from './common/Icon';
import { useTheme } from '../theme/ThemeContext';

function Login ({setOpenLogin}) {
  // Google renders its own button: dark variant in dark mode, re-mounted when the theme changes (I-09.22).
  const googleTheme = useTheme().resolved === 'dark' ? 'filled_black' : 'outline';
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [forgot, setForgot] = useState(false);
  const { t } = useTranslation('auth');
  const { t: tc } = useTranslation();

  const { login, loginWithGoogle } = useAuth();

  const handleLogin = (event) => {
    event?.preventDefault?.();
    if (!email.trim() || !password) {
      setErrorMessage(t('login.missing_fields'));
      return;
    }
    setLoading(true);

    login(email.trim(), password, () => {
      setOpenLogin(false);
      setLoading(false);
    }, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || t('login.failed'));
    });
  };

  const close = () => setOpenLogin(false);

  return (
    <DialogShell className="login-modal" onClose={loading ? undefined : close} labelledBy="login-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton={!loading} closeLabel={tc('action.close')} onHide={close}>
          <Modal.Title as="h2" id="login-title" className="h4">{t('login.title')}</Modal.Title>
        </Modal.Header>
        <Modal.Body className="d-flex justify-content-center">
          {forgot && <ForgotPasswordForm onBack={() => setForgot(false)} />}
          {!loading && !forgot && (
            <form onSubmit={handleLogin} noValidate>
              <div className="text-center my-1 pb-3">
                <span>{t('login.no_account')}</span> <span className="btn-link" {...clickable(() => setOpenLogin(false, true))}>{t('login.sign_up_link')}</span>
              </div>
              {errorMessage && (
              <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                  <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
              </Alert>
              )}
              <label htmlFor="login-email" className="form-label mb-0">{t('login.email')}</label>
              <input id="login-email" data-autofocus type="email" autoComplete="email" className="form-control my-2 login-control" placeholder={t('login.email')} value={email} onChange={(event) => setEmail(event.target.value)} />
              <label htmlFor="login-password" className="form-label mb-0 mt-2">{t('login.password')}</label>
              <input id="login-password" type="password" autoComplete="current-password" className="form-control my-2 login-control" placeholder={t('login.password')} value={password} onChange={(event) => setPassword(event.target.value)} />
              <div className="text-end">
                <span className="btn-link small" {...clickable(() => setForgot(true))}>{t('login.forgot')}</span>
              </div>
              <button type="submit" hidden aria-hidden="true" tabIndex={-1} />

              <Row className="mt-4 d-flex social-login">
                <WithGoogle>
                <GoogleLogin
                  key={googleTheme}
                  theme={googleTheme}
                  onSuccess={(credentialResponse) => {
                    setLoading(true);
                    loginWithGoogle(
                      credentialResponse,
                      () => {
                        setOpenLogin(false);
                        setLoading(false);
                      },
                      (error) => {
                        setLoading(false);
                        setErrorMessage(error?.message || t('login.google_failed'));
                      });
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
          <Button variant="secondary" onClick={close} disabled={loading}>{tc('action.close')}</Button>
          <Button variant="primary" onClick={handleLogin} disabled={loading}>{t('login.submit')}</Button>
        </Modal.Footer>
        )}
      </Modal.Dialog>
    </DialogShell>
  )
}

export default Login;
