import { differenceInYears } from 'date-fns';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Modal from 'react-bootstrap/Modal';
import Button from 'react-bootstrap/Button';
import { formatIsoDay, toApiDate, toDate } from '../util/dates';
import Form from 'react-bootstrap/Form';
import BotCheck, { Honeypot, botCheckReadyAt } from './common/BotCheck';
import { useAuth } from '../context/AuthContext';
import { GoogleLogin } from '@react-oauth/google';
import WithGoogle, { googleClientId } from './common/WithGoogle';
import { legalPath } from '../legal/pages';
import DialogShell from './common/DialogShell';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { clickable } from '../util/a11y';
import LoadingOverlay from './common/LoadingOverlay';
import DismissibleError from './common/DismissibleError';
import { ErrorSummary, FieldError, useFieldErrors } from './common/FormErrors';
import { inviteFromLink, useInviteRequired } from '../util/betaInvite';
import { useTheme } from '../theme/ThemeContext';
import { activeLanguage } from '../i18n';
import AppButton from './common/Button';
import Notice from './common/Notice';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/** Name and email from a Google ID token, for display only (the server verifies the token itself). */
export function googleIdentity(credential) {
  try {
    const payload = credential.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const data = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(payload), (c) => c.charCodeAt(0))));
    return { name: data.name || '', email: data.email || '' };
  } catch {
    return { name: '', email: '' };
  }
}
export const MIN_PASSWORD_LENGTH = 8;
export const MIN_AGE = 16;

function Signup ({ setOpenSignup, signup }) {
  const { preference: themePreference, resolved: resolvedTheme } = useTheme();
  const { setProfile } = useAuth();
  const { t } = useTranslation('auth');

  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [dateOfBirth, setDateOfBirth] = useState('');
  const [subscribeToNews, setSubscribeToNews] = useState(false);
  const [agreeWithTerms, setAgreeWithTerms] = useState(false);
  const inviteRequired = useInviteRequired();            // BR-19: private beta
  const [inviteCode, setInviteCode] = useState(inviteFromLink);
  const [botCheckPayload, setBotCheckPayload] = useState('');
  const [botCheckReady, setBotCheckReady] = useState(0);   // B-060: when the server will accept the solution
  const [queued, setQueued] = useState(false);              // submitted before that: sent as soon as it is
  const onBotCheck = useCallback((payload) => {
    setBotCheckPayload(payload);
    setBotCheckReady(payload ? botCheckReadyAt(payload) : 0);
  }, []);
  const [website, setWebsite] = useState('');
  // I-04.14: a Google ID token replaces name, email and password; the server reads them from the token.
  const [googleCredential, setGoogleCredential] = useState(null);
  const google = !!googleCredential;
  const googleUser = google ? googleIdentity(googleCredential) : null;
  const googleTheme = resolvedTheme === 'dark' ? 'filled_black' : 'outline';

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');


  // B-061: every problem is shown next to its field (aria-invalid) and listed in a summary that links to it.
  const problems = [];
  if (!google) {
    if (!name.trim()) problems.push({ field: 'name', message: t('validation.name_required') });
    if (!EMAIL_PATTERN.test(email.trim())) problems.push({ field: 'email', message: t('validation.email_invalid') });
    if (password.length < MIN_PASSWORD_LENGTH) problems.push({ field: 'password', message: t('validation.password_min', { min: MIN_PASSWORD_LENGTH }) });
    else if (password !== confirmPassword) problems.push({ field: 'confirmPassword', message: t('validation.password_mismatch') });
  }
  if (inviteRequired && !inviteCode.trim()) problems.push({ field: 'invite', message: t('validation.invite_required') });
  // I-13.11: 16+ only (the server checks too).
  if (!toDate(dateOfBirth)) problems.push({ field: 'dob', message: t('validation.dob_required') });
  else if (differenceInYears(new Date(), toDate(dateOfBirth)) < MIN_AGE) problems.push({ field: 'dob', message: t('validation.age_restricted', { age: MIN_AGE }) });
  if (!agreeWithTerms) problems.push({ field: 'terms-switch', message: t('validation.terms_required') });
  const validation = useFieldErrors(problems);
  const invalidClass = (field) => (validation.invalid(field) ? ' is-invalid' : '');

  const handleSignup = () => {
    if (!validation.validate()) {
      setErrorMessage('');
      setQueued(false);
      return;
    }

    if (!botCheckPayload || Date.now() < botCheckReady) {
      setErrorMessage('');
      setQueued(true);   // B-060: say "one moment" and send it once the check is done, no second click
      return;
    }

    setQueued(false);
    setLoading(true);

    signup({
      ...(google ? { google_credential: googleCredential } : { name: name.trim(), email: email.trim(), password }),
      // Required since I-13.11; never defaulted to today (FE-10). The server decides `source`.
      date_of_birth: toApiDate(dateOfBirth),
      agreed_with_terms: agreeWithTerms,
      ...(inviteRequired ? { invite_code: inviteCode.trim() } : {}),
      subscribed_to_news: subscribeToNews,
      altcha: botCheckPayload,
      website,
      theme: themePreference,          // the visitor's local choice carries over to the account (I-09.20)
      language: activeLanguage(),      // and so does the language (I-01.06)
    }, (data) => {
      setProfile(data);
      setOpenSignup(false);
      setLoading(false);
    }, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || t('signup.failed'))
    });
  };

  const latestSignup = useRef(handleSignup);
  latestSignup.current = handleSignup;
  useEffect(() => {
    if (!queued || !botCheckPayload) return undefined;
    const timer = setTimeout(() => latestSignup.current(), Math.max(0, botCheckReady - Date.now()));
    return () => clearTimeout(timer);
  }, [queued, botCheckPayload, botCheckReady]);

  return (
    <DialogShell className="login-modal" onClose={loading ? undefined : () => setOpenSignup(false)} labelledBy="signup-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
        <Modal.Header closeButton={!loading} closeLabel={t('common:action.close')} onHide={() => setOpenSignup(false)}>
          <Modal.Title as="h2" id="signup-title" className="h4">{t('signup.title')}</Modal.Title>
        </Modal.Header>
        <Modal.Body className="d-flex justify-content-center">
        {loading && <LoadingOverlay />}
          <form onSubmit={(event) => { event.preventDefault(); handleSignup(); }} noValidate>
            <div className="text-center my-1 py-2">
              <span>{t('signup.have_account')}</span> <span className="btn-link" {...clickable(() => setOpenSignup(false, true))}>{t('signup.log_in_link')}</span>
            </div>
            <ErrorSummary problems={validation.summary} />
            {errorMessage && <DismissibleError message={errorMessage} onClose={() => setErrorMessage('')} />}
            {queued && !errorMessage && <p className="small text-muted text-center" role="status">{t('validation.bot_check_pending')}</p>}
            {google ? (
              <Notice variant="info" icon="check">
                <div>{googleUser.email
                  ? t('signup.google_as', { who: googleUser.name ? `${googleUser.name} (${googleUser.email})` : googleUser.email })
                  : t('signup.google_generic')}</div>
                <button type="button" className="btn btn-link p-0" onClick={() => setGoogleCredential(null)}>{t('signup.google_undo')}</button>
              </Notice>
            ) : (
              <>
                {googleClientId() && (
                <div className="d-flex justify-content-center social-login my-2">
                  <WithGoogle>
                    <GoogleLogin
                      key={googleTheme}
                      theme={googleTheme}
                      text="signup_with"
                      onSuccess={(response) => { setErrorMessage(''); setGoogleCredential(response.credential); }}
                      onError={() => setErrorMessage(t('signup.google_failed'))}
                    />
                  </WithGoogle>
                </div>
                )}
                {googleClientId() && <p className="text-center text-muted small my-2">{t('signup.or_email')}</p>}
                <label htmlFor="name" className="form-label">{t('signup.name')}</label>
                <input id="name" type="text" className={`form-control my-2 login-control${invalidClass('name')}`} placeholder={t('signup.name')} value={name} onChange={(event) => setName(event.target.value)} data-autofocus {...validation.fieldProps('name')} />
                <FieldError id={validation.errorId('name')}>{validation.messageFor('name')}</FieldError>
                <label htmlFor="email" className="form-label">{t('signup.email')}</label>
                <input id="email" type="email" className={`form-control my-2 login-control${invalidClass('email')}`} placeholder={t('signup.email')} value={email} onChange={(event) => setEmail(event.target.value)} {...validation.fieldProps('email')} />
                <FieldError id={validation.errorId('email')}>{validation.messageFor('email')}</FieldError>
                <label htmlFor="password" className="form-label">{t('signup.password')}</label>
                <input id="password" type="password" autoComplete="new-password" minLength={MIN_PASSWORD_LENGTH} className={`form-control my-2 login-control${invalidClass('password')}`} placeholder={t('signup.password')} value={password} onChange={(event) => setPassword(event.target.value)} {...validation.fieldProps('password', 'password-strength')} />
                <FieldError id={validation.errorId('password')}>{validation.messageFor('password')}</FieldError>
                <PasswordStrengthMeter password={password} userInputs={[name, email]} />
                <label htmlFor="confirmPassword" className="form-label">{t('signup.password_confirm')}</label>
                <input id="confirmPassword" type="password" autoComplete="new-password" className={`form-control my-2 login-control${invalidClass('confirmPassword')}`} placeholder={t('signup.password_confirm')} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} {...validation.fieldProps('confirmPassword')} />
                <FieldError id={validation.errorId('confirmPassword')}>{validation.messageFor('confirmPassword')}</FieldError>
              </>
            )}
            {inviteRequired && (
              <>
                <label htmlFor="invite" className="form-label">{t('signup.invite')}</label>
                <input id="invite" type="text" autoComplete="off" autoCapitalize="characters" spellCheck={false}
                  className={`form-control my-2${invalidClass('invite')}`} value={inviteCode}
                  onChange={(event) => setInviteCode(event.target.value)} {...validation.fieldProps('invite', 'invite-help')} />
                <FieldError id={validation.errorId('invite')}>{validation.messageFor('invite')}</FieldError>
                <Form.Text id="invite-help" className="d-block fw-light helper-text mb-2" muted>{t('signup.invite_help')}</Form.Text>
              </>
            )}
            <label htmlFor="dob" className="form-label">{t('signup.dob')}</label>
            {/* Native date field (I-13.11): keyboard-, screen-reader- and phone-friendly; autofill knows "bday". */}
            <input id="dob" type="date" autoComplete="bday" required className={`form-control mb-2${invalidClass('dob')}`}
              max={formatIsoDay(new Date())} value={dateOfBirth ? formatIsoDay(dateOfBirth) : ''}
              onChange={(event) => setDateOfBirth(event.target.value ? toApiDate(toDate(event.target.value)) || '' : '')}
              {...validation.fieldProps('dob', 'dob-help')} />
            <FieldError id={validation.errorId('dob')}>{validation.messageFor('dob')}</FieldError>
            <Form.Text id="dob-help" className="d-block fw-light helper-text mb-2" muted>{t('signup.dob_help')}</Form.Text>

            <Form.Check // prettier-ignore
              type="checkbox"
              id="subscribe-switch"
              className="mt-3"
              checked={subscribeToNews}
              label={t('signup.news')}
              onChange={(event) => setSubscribeToNews(event.target.checked)}
            />

            <Form.Check // prettier-ignore
              type="checkbox"
              id="terms-switch"
              className="mt-3"
              checked={agreeWithTerms}
              label={t('signup.terms')}
              isInvalid={validation.invalid('terms-switch')}
              onChange={(event) => setAgreeWithTerms(event.target.checked)}
              {...validation.fieldProps('terms-switch', 'terms-documents')}
            />
            <FieldError id={validation.errorId('terms-switch')}>{validation.messageFor('terms-switch')}</FieldError>
            {/* SF-039: the documents being agreed to, opened next to the form so nothing typed is lost */}
            <ul id="terms-documents" className="list-inline small ms-5 mb-0">
              <li className="list-inline-item"><a href={legalPath('terms')} target="_blank" rel="noreferrer">{t('reconsent.terms')}</a></li>
              <li className="list-inline-item"><a href={legalPath('privacy')} target="_blank" rel="noreferrer">{t('reconsent.privacy')}</a></li>
            </ul>

            <Honeypot value={website} onChange={setWebsite} />
            <BotCheck onChange={onBotCheck} />
          </form>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="ghost" onClick={() => setOpenSignup(false)} disabled={loading}>{t('common:action.close')}</Button>
          <AppButton variant="primary" onClick={handleSignup} loading={loading}>{t('signup.submit')}</AppButton>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  )
}

export default Signup;