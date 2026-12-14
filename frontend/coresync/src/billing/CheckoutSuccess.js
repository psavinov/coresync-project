import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { getSubscriptionAPICall } from '../util/api/billing.api';
import styles from './Pricing.module.css';

export const POLL_MS = 1000;
export const POLL_LIMIT_MS = 10000;

/**
 * /billing/success (E-10.14): Stripe sends the buyer back here. Nothing is granted from this page: it polls the
 * subscription until the webhook has made the plan active (≤ 10 s), refreshes the entitlements, then celebrates;
 * if the webhook is slower it says so instead of guessing.
 */
export default function CheckoutSuccess() {
  const { t } = useTranslation('landing');
  const { profile, refreshEntitlements } = useAuth();
  const [state, setState] = useState({ phase: 'waiting', sub: null });
  const started = useRef(Date.now());

  useEffect(() => {
    let timer = null;
    let stopped = false;
    const check = () => {
      getSubscriptionAPICall(profile._id, profile.token).then((sub) => {
        if (stopped) return;
        if (['active', 'trialing'].includes(sub.status) && sub.role_active) {
          refreshEntitlements?.();
          setState({ phase: 'done', sub });
        } else if (Date.now() - started.current >= POLL_LIMIT_MS) {
          setState({ phase: 'slow', sub });
        } else {
          timer = setTimeout(check, POLL_MS);
        }
      }).catch(() => {
        if (stopped) return;
        if (Date.now() - started.current >= POLL_LIMIT_MS) setState({ phase: 'slow', sub: null });
        else timer = setTimeout(check, POLL_MS);
      });
    };
    check();
    return () => { stopped = true; clearTimeout(timer); };
  }, [profile._id, profile.token, refreshEntitlements]);

  return (
    <article className={styles.page} aria-live="polite">
      {state.phase === 'waiting' && (
        <p className="d-flex align-items-center gap-2"><Spinner animation="border" size="sm" aria-hidden="true" />{t('billing.success.waiting')}</p>
      )}
      {state.phase === 'done' && (
        <>
          <h1 className="h2"><Icon name="sparkles" /> {t('billing.success.title', { plan: state.sub.plan_name || state.sub.plan })}</h1>
          <p>{state.sub.status === 'trialing' ? t('billing.success.trial') : t('billing.success.body')}</p>
          <Link className="btn btn-primary" to="/app">{t('billing.success.continue')}</Link>
        </>
      )}
      {state.phase === 'slow' && (
        <Alert variant="info">
          <p className="mb-2">{t('billing.success.slow')}</p>
          <Link to="/settings/subscription">{t('billing.success.check_settings')}</Link>
        </Alert>
      )}
    </article>
  );
}
