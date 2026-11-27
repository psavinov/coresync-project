import React, { useEffect, useRef, useState } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import { resendVerificationAPICall, verifyEmailAPICall } from '../util/api/user.api';

export const VERIFY_PATH = '/verify-email';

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
 * Handles the link from the verification email (`/verify-email?token=…`), then
 * returns the address bar to `/` (plans/11 I-05.05). Until the router exists (I-04.01)
 * it's a path check on load.
 */
export function VerifyEmailLanding() {
  const { t } = useTranslation('auth');
  const { profile, setProfile } = useAuth();
  const [result, setResult] = useState(null);
  const handled = useRef(false);

  useEffect(() => {
    if (handled.current || window.location.pathname !== VERIFY_PATH) return;
    handled.current = true;
    const emailToken = new URLSearchParams(window.location.search).get('token') || '';
    window.history.replaceState(null, '', '/');
    verifyEmailAPICall(emailToken,
      () => setResult({ ok: true }),
      (error) => setResult({ ok: false, message: error?.message }));
  }, []);

  useEffect(() => {
    if (result?.ok && profile && profile.email_verified === false) {
      setProfile({ ...profile, email_verified: true });
    }
  }, [result, profile, setProfile]);

  if (!result) return null;
  return (
    <Alert variant={result.ok ? 'success' : 'danger'} dismissible onClose={() => setResult(null)} className="mt-2 mb-0" style={NOTICE_STYLE} role="status">
      {result.ok ? t('verify.confirmed') : (result.message || t('verify.invalid'))}
    </Alert>
  );
}

/** Reminder shown to logged-in users whose address isn't confirmed yet, with a resend button. */
export function EmailVerificationBanner() {
  const { t } = useTranslation('auth');
  const { profile } = useAuth();
  const [state, setState] = useState('idle');   // idle | sending | sent | error
  const [hidden, setHidden] = useState(false);

  if (!profile || profile.email_verified !== false || hidden) return null;

  const resend = () => {
    setState('sending');
    resendVerificationAPICall(profile.token, () => setState('sent'), () => setState('error'));
  };

  return (
    <Alert variant="warning" dismissible onClose={() => setHidden(true)} className="mt-2 mb-0 d-flex flex-wrap align-items-center gap-2" style={NOTICE_STYLE}>
      <span><Trans t={t} i18nKey="verify.pending" values={{ email: profile.email }} components={{ strong: <strong /> }} /></span>
      {state === 'sent' && <span role="status">{t('verify.resent')}</span>}
      {state === 'error' && <span role="alert">{t('verify.resend_failed')}</span>}
      {state !== 'sent' && (
        <Button size="sm" variant="outline-secondary" onClick={resend} disabled={state === 'sending'}>
          {state === 'sending' ? t('verify.sending') : t('verify.resend')}
        </Button>
      )}
    </Alert>
  );
}
