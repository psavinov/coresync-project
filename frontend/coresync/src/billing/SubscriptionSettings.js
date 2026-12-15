import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Alert from 'react-bootstrap/Alert';
import Button from '../components/common/Button';
import Chip from '../components/common/Chip';
import Skeleton from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';
import { usePlan } from '../context/useEntitlement';
import { formatDisplayDate } from '../util/dates';
import { createPortalAPICall, getSubscriptionAPICall } from '../util/api/billing.api';
import { redirect } from './CheckoutDialog';
import { formatMoney } from './money';
import { useSalesOpen } from './useSalesOpen';

const TONES = { active: 'success', trialing: 'info', past_due: 'warning', unpaid: 'danger' };
const CURRENT = ['active', 'trialing', 'past_due'];

/** What the renewal line says for a subscription (exported for tests). */
export function renewalKey(sub) {
  if (sub.status === 'trialing') return sub.cancel_at_period_end ? 'subscription.trial_ends_cancel' : 'subscription.trial_ends';
  if (sub.status === 'past_due') return 'subscription.past_due_until';
  if (sub.cancel_at_period_end || sub.cancel_at) return 'subscription.ends_on';
  if (sub.status === 'active') return 'subscription.renews_on';
  return null;
}

/**
 * Settings › Subscription (E-10.13): the plan, its status and renewal or end date, a past-due banner, and Manage
 * billing (Stripe's Customer Portal: payment method, invoices, plan change, cancel, resume).
 */
export default function SubscriptionSettings() {
  const { t } = useTranslation('settings');
  const { profile } = useAuth();
  const plan = usePlan();
  const open = useSalesOpen();   // beta: no upgrade or billing buttons while paid plans aren't on sale
  const [sub, setSub] = useState(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getSubscriptionAPICall(profile._id, profile.token).then(setSub).catch(() => setFailed(true));
  }, [profile._id, profile.token]);

  const manage = () => {
    setBusy(true);
    setError('');
    createPortalAPICall(profile.token).then(({ url }) => redirect.to(url))
      .catch((err) => { setBusy(false); setError(err?.message || t('subscription.portal_failed')); });
  };

  if (failed) return <Alert variant="warning">{t('subscription.load_failed')}</Alert>;
  if (!sub) return <Skeleton kind="list" label={t('subscription.loading')} />;
  const current = CURRENT.includes(sub.status);

  return (
    <section aria-labelledby="subscription-title">
      <h3 id="subscription-title" className="h5">{t('subscription.title')}</h3>
      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      <Details sub={sub} fallbackName={plan?.plan_name || t('subscription.free')} />
      {!current && <p className="mt-2 mb-0" data-testid="upgrade-pitch">{t(open ? 'subscription.upgrade_pitch' : 'subscription.upgrade_pitch_soon')}</p>}
      <div className="d-flex flex-wrap gap-2 mt-3">
        {open && sub.has_billing_account && (
          <Button variant={current ? 'primary' : 'secondary'} onClick={manage} loading={busy}>{t('subscription.manage')}</Button>
        )}
        <Link className={`btn ${current || !open ? 'btn-ghost' : 'btn-primary'}`} to="/pricing">
          {t(current || !open ? 'subscription.compare' : 'subscription.upgrade')}
        </Link>
      </div>
      {open && <p className="text-muted small mt-3">{t('subscription.portal_help')}</p>}
    </section>
  );
}

/** Plan name, status badge, price, renewal or end date, and the past-due banner. */
function Details({ sub, fallbackName }) {
  const { t, i18n } = useTranslation('settings');
  const current = CURRENT.includes(sub.status);
  const end = sub.status === 'trialing' ? sub.trial_end : (sub.cancel_at || sub.current_period_end);
  const key = current ? renewalKey(sub) : null;
  return (
    <>
      {sub.status === 'past_due' && (
        <Alert variant="warning" data-testid="past-due-banner">
          {t('subscription.past_due', { date: formatDisplayDate(end) })}
        </Alert>
      )}
      <p className="d-flex flex-wrap align-items-center gap-2 mb-1">
        <strong>{current ? (sub.plan_name || sub.plan) : fallbackName}</strong>
        {sub.status !== 'none' && <Chip variant="status" tone={TONES[sub.status] || 'neutral'}>{t(`subscription.status.${sub.status}`, { defaultValue: sub.status })}</Chip>}
      </p>
      {current && sub.amount != null && (
        <p className="mb-1">
          {formatMoney(sub.amount, sub.currency, i18n.resolvedLanguage)}{' '}
          {t(sub.interval === 'year' ? 'subscription.per_year' : 'subscription.per_month')}
        </p>
      )}
      {key && end && <p className="mb-1">{t(key, { date: formatDisplayDate(end) })}</p>}
      {current && sub.role_active === false && <p className="text-muted small">{t('subscription.activating')}</p>}
      {!current && sub.status !== 'none' && <p className="text-muted">{t('subscription.ended')}</p>}
    </>
  );
}
