import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import { useState } from 'react';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from '../context/AuthContext';
import Alert from 'react-bootstrap/Alert';
import { GoogleLogin } from "@react-oauth/google";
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

  const { login, loginWithGoogle } = useAuth();

  const handleLogin = (event) => {
    event?.preventDefault?.();
    if (!email.trim() || !password) {
      setErrorMessage("Please enter your email and password.");
      return;
    }
    setLoading(true);

    login(email.trim(), password, () => {
      setOpenLogin(false);
      setLoading(false);
    }, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || "Unable to login, please try again later.");
    });
  };

  const close = () => setOpenLogin(false);

  return (
    <DialogShell className="login-modal" onClose={loading ? undefined : close} labelledBy="login-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton={!loading} onHide={close}>
          <Modal.Title as="h2" id="login-title" className="h4">CORESYNC Login</Modal.Title>
        </Modal.Header>
        <Modal.Body className="d-flex justify-content-center">
          {forgot && <ForgotPasswordForm onBack={() => setForgot(false)} />}
          {!loading && !forgot && (
            <form onSubmit={handleLogin} noValidate>
              <div className="text-center my-1 pb-3">
                <span>Don't have an account yet?</span> <span className="btn-link" {...clickable(() => setOpenLogin(false, true))}>Sign Up</span>!
              </div>
              {errorMessage && (
              <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                  <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
              </Alert>
              )}
              <label htmlFor="login-email" className="form-label mb-0">Email</label>
              <input id="login-email" data-autofocus type="email" autoComplete="email" className="form-control my-2 login-control" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} />
              <label htmlFor="login-password" className="form-label mb-0 mt-2">Password</label>
              <input id="login-password" type="password" autoComplete="current-password" className="form-control my-2 login-control" placeholder="Password" value={password} onChange={(event) => setPassword(event.target.value)} />
              <div className="text-end">
                <span className="btn-link small" {...clickable(() => setForgot(true))}>Forgot your password?</span>
              </div>
              <button type="submit" hidden aria-hidden="true" tabIndex={-1} />

              <Row className="mt-4 d-flex social-login">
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
                        setErrorMessage(error?.message || "Unable to login with Google, please try again later.");
                      });
                  }}
                  onError={() =>
                    setErrorMessage("Unable to login with Google, please try again later.")
                  }
                />
              </Row>
            </form>
          )}

          {loading && (
            <Spinner animation="border" role="status" className="my-4 pt-1">
              <span className="visually-hidden">Logging in...</span>
            </Spinner>
          )}
        </Modal.Body>
        {!forgot && (
        <Modal.Footer>
          <Button variant="secondary" onClick={close} disabled={loading}>Close</Button>
          <Button variant="primary" onClick={handleLogin} disabled={loading}>Login</Button>
        </Modal.Footer>
        )}
      </Modal.Dialog>
    </DialogShell>
  )
}

export default Login;
