import React, { useEffect, useRef, useState } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import {
  cancelEmailChangeByLinkAPICall, confirmEmailChangeAPICall, resendVerificationAPICall, verifyEmailAPICall,
} from '../util/api/user.api';

export const VERIFY_PATH = '/verify-email';
export const CONFIRM_EMAIL_PATH = '/confirm-email';               // B-018: link sent to the new address
export const CANCEL_EMAIL_CHANGE_PATH = '/cancel-email-change';   // B-018: link sent to the current address

// Path -> [API call, success message key, profile change for a signed-in user]
const LINKS = {
  [VERIFY_PATH]: [verifyEmailAPICall, 'verify.confirmed', () => ({ email_verified: true })],
  [CONFIRM_EMAIL_PATH]: [confirmEmailChangeAPICall, 'verify.change_confirmed',
    (profile, data) => ({ email: data?.email || profile.pending_email, email_verified: true, pending_email: null, email_status: null })],
  [CANCEL_EMAIL_CHANGE_PATH]: [cancelEmailChangeByLinkAPICall, 'verify.change_cancelled', () => ({ pending_email: null })],
};

// Sticky, not fixed: pinned below the header, but it takes its own space, so pages (which start at the top) are
// pushed down instead of hidden under it.
const NOTICE_AREA_STYLE = {
  position: 'sticky', top: 96, left: 0, right: 0, zIndex: 996,
  display: 'flex', flexDirection: 'column', alignItems: 'center', pointerEvents: 'none',
};
const NOTICE_STYLE = { pointerEvents: 'auto', maxWidth: 720, width: 'calc(100% - 2rem)' };

/** Notices pinned just below the fixed header (replaced by toasts in I-04.04). */
export function NoticeArea({ children }) {
  return <div style={NOTICE_AREA_STYLE}>{children}</div>;
}

/**
 * Handles the links from account emails, then returns the address bar to `/`: verification (`/verify-email?token=…`,
 * plans/11 I-05.05) and an email change's confirm / cancel links (B-018). A path check on load.
 */
export function VerifyEmailLanding() {
  const { t } = useTranslation('auth');
  const { profile, setProfile } = useAuth();
  const [result, setResult] = useState(null);
  const handled = useRef(false);

  useEffect(() => {
    const path = window.location.pathname;
    if (handled.current || !LINKS[path]) return;
    handled.current = true;
    const emailToken = new URLSearchParams(window.location.search).get('token') || '';
    window.history.replaceState(null, '', '/');
    LINKS[path][0](emailToken,
      (data) => setResult({ ok: true, path, data }),
      (error) => setResult({ ok: false, path, message: error?.message }));
  }, []);

  const applied = useRef(false);
  useEffect(() => {
    if (!result?.ok || !profile || applied.current) return;
    applied.current = true;
    const change = LINKS[result.path][2](profile, result.data);
    if (Object.entries(change).some(([key, value]) => (profile[key] ?? null) !== value)) setProfile({ ...profile, ...change });
  }, [result, profile, setProfile]);

  if (!result) return null;
  // B-062: a used or broken confirmation link: already confirmed → say so; unconfirmed → a new link from here.
  const verifyFailed = !result.ok && result.path === VERIFY_PATH;
  if (verifyFailed && profile?.email_verified) {
    return (
      <Alert variant="info" dismissible onClose={() => setResult(null)} className="mt-2 mb-0" style={NOTICE_STYLE} role="status">
        {t('verify.already_confirmed')}
      </Alert>
    );
  }
  return (
    <Alert variant={result.ok ? 'success' : 'danger'} dismissible onClose={() => setResult(null)}
      className="mt-2 mb-0 d-flex flex-wrap align-items-center gap-2" style={NOTICE_STYLE} role="status">
      <span>{result.ok ? t(LINKS[result.path][1]) : (verifyFailed ? t('verify.invalid') : (result.message || t('verify.invalid')))}</span>
      {verifyFailed && (profile ? <ResendLink /> : <span>{t('verify.invalid_log_in')}</span>)}
    </Alert>
  );
}

/** "Resend link" for a signed-in user whose address isn't confirmed, with its own sent / failed status. */
function ResendLink() {
  const { t } = useTranslation('auth');
  const { profile } = useAuth();
  const [state, setState] = useState('idle');   // idle | sending | sent | error
  const resend = () => {
    setState('sending');
    resendVerificationAPICall(profile.token, () => setState('sent'), () => setState('error'));
  };
  return (
    <>
      {state === 'sent' && <span role="status">{t('verify.resent')}</span>}
      {state === 'error' && <span role="alert">{t('verify.resend_failed')}</span>}
      {state !== 'sent' && (
        <Button size="sm" variant="outline-secondary" onClick={resend} disabled={state === 'sending'}>
          {state === 'sending' ? t('verify.sending') : t('verify.resend')}
        </Button>
      )}
    </>
  );
}

/** Reminder shown to logged-in users whose address isn't confirmed yet, with a resend button. */
export function EmailVerificationBanner() {
  const { t } = useTranslation('auth');
  const { profile } = useAuth();
  const [hidden, setHidden] = useState(false);

  if (!profile || profile.email_verified !== false || hidden) return null;

  return (
    <Alert variant="warning" dismissible onClose={() => setHidden(true)} className="mt-2 mb-0 d-flex flex-wrap align-items-center gap-2" style={NOTICE_STYLE}>
      <span><Trans t={t} i18nKey="verify.pending" values={{ email: profile.email }} components={{ strong: <strong /> }} /></span>
      <ResendLink />
    </Alert>
  );
}
