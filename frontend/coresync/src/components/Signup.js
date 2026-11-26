import React, { useEffect, useState } from 'react';
import Modal from 'react-bootstrap/Modal';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Spinner from 'react-bootstrap/Spinner';
import { formatIsoDay, toApiDate, toDate } from '../util/dates';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import DatePickerPopover from '../util/DatePickerPopover';
import Form from 'react-bootstrap/Form';
import BotCheck, { Honeypot } from './common/BotCheck';
import { useAuth } from '../context/AuthContext';
import { useGoogleLogin } from '@react-oauth/google';
import DialogShell from './common/DialogShell';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { clickable } from '../util/a11y';
import Icon from './common/Icon';
import { useTheme } from '../theme/ThemeContext';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
export const MIN_PASSWORD_LENGTH = 8;

function Signup ({ setOpenSignup, signup }) {
  const { preference: themePreference } = useTheme();
  const { setProfile } = useAuth();

  const googleLogin = useGoogleLogin({
    flow: 'implicit',
    onSuccess: (tokenResponse) => {
      setLoading(true);
      fetch('https://www.googleapis.com/oauth2/v3/userinfo', {
        headers: {
          Authorization: `Bearer ${tokenResponse.access_token}`,
        },
      })
      .then((response) => response.json())
      .then((data) => {
        setLoading(false);
        setEmail(data.email);
        setName(data.name);
      })
      .catch((error) => {
        setLoading(false);
        setGoogle(false);
        setErrorMessage("Unable to signup with Google, please try again later.");
      });
    },
    onError: () => {
      setGoogle(false);
      setErrorMessage("Unable to signup with Google, please try again later.");
    }
  });

  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [dateOfBirth, setDateOfBirth] = useState('');
  const [subscribeToNews, setSubscribeToNews] = useState(false);
  const [agreeWithTerms, setAgreeWithTerms] = useState(false);
  const [botCheckPayload, setBotCheckPayload] = useState('');
  const [website, setWebsite] = useState('');
  const [openDatePicker, setOpenDatePicker] = useState(false);
  const [google, setGoogle] = useState(false);

  useEffect(() => {
    if (google) {
      googleLogin();
    }
  }, [google, googleLogin]);

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const dobPopover = DatePickerPopover({
    show: openDatePicker,
    selectedDate: toDate(dateOfBirth) || undefined,
    selectedCallback: (date) => {
      setDateOfBirth(toApiDate(date) || '');
      setOpenDatePicker(false);
    }
  });

  const handleSignup = () => {
    if (!name.trim()) {
      setErrorMessage("Please enter your name.");
      return;
    }

    if (!EMAIL_PATTERN.test(email.trim())) {
      setErrorMessage("Please enter a valid email address.");
      return;
    }

    if (password.length < MIN_PASSWORD_LENGTH) {
      setErrorMessage(`Password must be at least ${MIN_PASSWORD_LENGTH} characters.`);
      return;
    }

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match.");
      return;
    }

    if (!agreeWithTerms) {
      setErrorMessage("You must agree with terms and conditions.");
      return;
    }

    if (!botCheckPayload) {
      setErrorMessage("Please wait a moment while we check you're not a bot.");
      return;
    }

    setLoading(true);

    signup({
      name: name.trim(),
      email: email.trim(),
      password,
      // Optional: never default to today (FE-10). The server decides `source`.
      date_of_birth: toApiDate(dateOfBirth),
      agreed_with_terms: agreeWithTerms,
      subscribed_to_news: subscribeToNews,
      altcha: botCheckPayload,
      website,
      theme: themePreference,          // the visitor's local choice carries over to the account (I-09.20)
    }, (data) => {
      setProfile(data);
      setOpenSignup(false);
      setLoading(false);
    }, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || "Unable to signup, please try again later.")
    });
  };

  return (
    <DialogShell className="login-modal" onClose={loading ? undefined : () => setOpenSignup(false)} labelledBy="signup-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton={!loading} onHide={() => setOpenSignup(false)}>
          <Modal.Title as="h2" id="signup-title" className="h4">CORESYNC Signup</Modal.Title>
        </Modal.Header>
        <Modal.Body className="d-flex justify-content-center">
        {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
          <form onSubmit={(event) => { event.preventDefault(); handleSignup(); }} noValidate>
            <div className="text-center my-1 py-2">
              <span>Already have account?</span> <span className="btn-link" {...clickable(() => setOpenSignup(false, true))}>Login</span>!
            </div>
            {errorMessage && (
            <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
            </Alert>
            )}
            <Form.Check // prettier-ignore
              type="switch"
              id="google-switch"
              className="mb-2"
              checked={google}
              label="Use Google account to signup"
              onChange={(event) => setGoogle(event.target.checked)}
            />
            <label htmlFor="name" className="form-label">Name</label>
            <input id="name" type="text" className="form-control my-2 login-control" placeholder="Name" value={name} onChange={(event) => setName(event.target.value)} autoFocus disabled={google}/>
            <label htmlFor="email" className="form-label">Email</label>
            <input id="email" type="email" className="form-control my-2 login-control" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} disabled={google}/>
            <label htmlFor="password" className="form-label">Password</label>
            <input id="password" type="password" autoComplete="new-password" minLength={MIN_PASSWORD_LENGTH} className="form-control my-2 login-control" placeholder="Password" aria-describedby="password-strength" value={password} onChange={(event) => setPassword(event.target.value)} />
            <PasswordStrengthMeter password={password} userInputs={[name, email]} />
            <label htmlFor="confirmPassword" className="form-label">Confirm password</label>
            <input id="confirmPassword" type="password" autoComplete="new-password" className="form-control my-2 login-control" placeholder="Confirm password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
            <label htmlFor="dob" className="form-label">Date of birth</label>
            <OverlayTrigger trigger="click" placement="bottom" overlay={dobPopover} show={openDatePicker}>
              <input id="dob" type="text" className="form-control mb-2" placeholder="Date of birth (optional)" value={formatIsoDay(dateOfBirth)} onClick={() => setOpenDatePicker(true)} readOnly={true}/>
            </OverlayTrigger>

            <Form.Check // prettier-ignore
              type="switch"
              id="subscribe-switch"
              className="mt-3"
              checked={subscribeToNews}
              label="Subscribe to the latest project news"
              onChange={(event) => setSubscribeToNews(event.target.checked)}
            />

            <Form.Check // prettier-ignore
              type="switch"
              id="terms-switch"
              className="mt-3"
              checked={agreeWithTerms}
              label="I agree to the Terms of service and Privacy policy"
              onChange={(event) => setAgreeWithTerms(event.target.checked)}
            />

            <Honeypot value={website} onChange={setWebsite} />
            <BotCheck onChange={setBotCheckPayload} />
          </form>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setOpenSignup(false)} disabled={loading}>Close</Button>
          <Button variant="primary" onClick={handleSignup} disabled={loading}>Signup</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  )
}

export default Signup;