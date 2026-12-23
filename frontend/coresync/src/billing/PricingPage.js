import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router-dom';
import Alert from 'react-bootstrap/Alert';
import Form from 'react-bootstrap/Form';
import Button from '../components/common/Button';
import Icon from '../components/common/Icon';
import Skeleton from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';
import { usePlan } from '../context/useEntitlement';
import { featureName } from '../util/api/errorMessages';
import { createPortalAPICall, getPlansAPICall, getSubscriptionAPICall } from '../util/api/billing.api';
import CheckoutDialog, { redirect } from './CheckoutDialog';
import { CURRENCIES, formatMoney, preferredCurrency, priceOf } from './money';
import styles from './Pricing.module.css';

/** Rows of the comparison table (plan 07 features), in reading order. */
export const FEATURE_ROWS = [
  'values.max', 'reports.history.max_age_days', 'reports.history.max_snapshots', 'reports.compare',
  'reports.auto_weekly', 'suggestions.actions', 'suggestions.requests_per_day', 'social.chat', 'social.max_contacts',
  'social.invites_per_week', 'ai.requests_per_day', 'suggestions.ai',
];
const CURRENT_STATUSES = ['active', 'trialing', 'past_due'];
const INTERVALS = ['month', 'year'];
/** I-07.15: links to a plan we no longer sell open its successor. */
const SUCCESSORS = { advanced: 'premium' };

function Cell({ grant }) {
  const { t } = useTranslation('landing');
  if (!grant) return <span aria-label={t('billing.not_included')}>{t('billing.dash')}</span>;
  if ('enabled' in grant) {
    return grant.enabled
      ? <span><Icon name="check" className={styles.yes} /><span className="visually-hidden">{t('billing.included')}</span></span>
      : <span aria-label={t('billing.not_included')}>{t('billing.dash')}</span>;
  }
  if (grant.limit === null || grant.limit === undefined) return <span>{t('billing.unlimited')}</span>;
  return grant.limit === 0 ? <span aria-label={t('billing.not_included')}>{t('billing.dash')}</span> : <span>{grant.limit}</span>;
}

/**
 * /pricing (E-10.11): Free and Premium side by side with a monthly / yearly switch, VAT-inclusive prices
 * from `GET /billing/plans`, and a comparison table built from each plan's features. `?plan=<id>&interval=year`
 * opens the checkout for that plan (upgrade prompts link here, E-10.12). While paid plans can't be bought
 * (BILLING_ENABLED off for the beta, or Stripe not set up) they keep their prices but get a dashed border and
 * "Coming soon!" instead of any button, in the card and in the comparison table.
 */
export default function PricingPage() {
  const { t, i18n } = useTranslation('landing');
  const { profile, initializing } = useAuth();
  const current = usePlan();
  const navigate = useNavigate();
  const { search } = useLocation();
  const query = useMemo(() => new URLSearchParams(search), [search]);
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [interval, setBillingInterval] = useState(query.get('interval') === 'year' ? 'year' : 'month');
  const [currency, setCurrency] = useState(() => (CURRENCIES.includes(query.get('currency')) ? query.get('currency') : preferredCurrency()));
  const [subscription, setSubscription] = useState(null);
  const [chosen, setChosen] = useState(null);
  const [portalBusy, setPortalBusy] = useState(false);
  const [message, setMessage] = useState(query.get('checkout') === 'cancelled' ? t('billing.cancelled') : '');

  useEffect(() => {
    getPlansAPICall().then(setData).catch(() => setFailed(true));
  }, []);
  useEffect(() => {
    if (!profile) { setSubscription(null); return; }
    getSubscriptionAPICall(profile._id, profile.token).then(setSubscription).catch(() => setSubscription(null));
  }, [profile]);

  const subscribed = CURRENT_STATUSES.includes(subscription?.status);
  const choose = useCallback((plan) => {
    if (!profile) {
      navigate('/', { state: { login: true } });
      return;
    }
    setChosen(plan);
  }, [profile, navigate]);

  // An upgrade prompt's link preselects a plan: open its checkout once the plans and the session are known.
  const wanted = SUCCESSORS[query.get('plan')] || query.get('plan');
  useEffect(() => {
    if (!wanted || !data?.available || initializing || !profile || subscription === null || subscribed) return;
    const plan = data.plans.find((p) => p.id === wanted);
    if (plan) setChosen(plan);
  }, [wanted, data, initializing, profile, subscription, subscribed]);

  const manage = () => {
    setPortalBusy(true);
    createPortalAPICall(profile.token).then(({ url }) => redirect.to(url))
      .catch((err) => { setPortalBusy(false); setMessage(err?.message || t('billing.checkout.failed')); });
  };

  if (failed) return <div className={styles.page}><Alert variant="warning">{t('billing.load_failed')}</Alert></div>;
  if (!data) return <div className={styles.page}><Skeleton kind="grid" label={t('billing.loading')} /></div>;

  const columns = [{ id: data.free.id, name: data.free.name, features: data.free.features, free: true }, ...data.plans];
  const currentPlan = current?.plan || (profile ? data.free.id : null);
  const soon = !data.available;
  const isSoon = (plan) => soon && !plan.free;
  const planName = (plan) => t(`pricing.plans.${plan.id}.name`, { defaultValue: plan.name });

  const action = (plan) => {
    if (plan.free) {
      if (!profile) return <Button variant="secondary" onClick={() => navigate('/', { state: { login: true } })}>{t('billing.start_free')}</Button>;
      return currentPlan === plan.id ? <span className={styles.current}>{t('billing.your_plan')}</span> : null;
    }
    if (soon) {
      return currentPlan === plan.id ? <span className={styles.current}>{t('billing.your_plan')}</span>
        : <p className={styles.soonText}>{t('billing.coming_soon')}</p>;
    }
    if (currentPlan === plan.id && subscribed) {
      return <Button variant="secondary" onClick={manage} loading={portalBusy}>{t('billing.manage')}</Button>;
    }
    if (subscribed) {
      return <Button variant="secondary" onClick={manage} loading={portalBusy}>{t('billing.switch', { plan: planName(plan) })}</Button>;
    }
    if (currentPlan === plan.id) return <span className={styles.current}>{t('billing.your_plan')}</span>;
    return (
      <Button variant="primary" onClick={() => choose(plan)}>
        {plan.trial_days > 0 ? t('billing.try', { plan: planName(plan), days: plan.trial_days }) : t('billing.choose', { plan: planName(plan) })}
      </Button>
    );
  };

  return (
    <article className={styles.page} aria-labelledby="pricing-page-title">
      <h1 id="pricing-page-title" className="h2">{t('billing.title')}</h1>
      <p className="text-muted">{t('billing.intro')}</p>
      {message && <Alert variant="info" dismissible onClose={() => setMessage('')}>{message}</Alert>}
      {!data.available && <Alert variant="secondary">{t('billing.not_available')}</Alert>}

      <div className={styles.controls}>
        <div className="btn-group" role="group" aria-label={t('billing.interval_label')}>
          {INTERVALS.map((value) => (
            <button key={value} type="button" aria-pressed={interval === value} onClick={() => setBillingInterval(value)}
              className={`btn btn-sm ${interval === value ? 'btn-primary' : 'btn-secondary'}`}>
              {t(value === 'year' ? 'billing.yearly' : 'billing.monthly')}
            </button>
          ))}
        </div>
        {interval === 'year' && <span className={styles.save}>{t('billing.yearly_saving')}</span>}
        <Form.Select size="sm" className={styles.currency} value={currency} aria-label={t('billing.currency_label')}
          onChange={(e) => setCurrency(e.target.value)}>
          {CURRENCIES.map((cur) => <option key={cur} value={cur}>{cur.toUpperCase()}</option>)}
        </Form.Select>
      </div>

      <div className="row g-4">
        {columns.map((plan) => {
          const amount = plan.free ? 0 : priceOf(plan, interval, currency);
          const monthly = !plan.free && interval === 'year' && amount !== null ? Math.round(amount / 12) : null;
          return (
            <div key={plan.id} className="col-md-6">
              <section className={`${styles.card} ${currentPlan === plan.id ? styles.isCurrent : ''} ${isSoon(plan) && currentPlan !== plan.id ? styles.soon : ''}`}
                aria-labelledby={`plan-card-${plan.id}`} data-testid={`pricing-${plan.id}`}>
                <h2 id={`plan-card-${plan.id}`} className="h4">{planName(plan)}</h2>
                <p className={styles.price}>
                  <span className={styles.amount}>{formatMoney(amount, currency, i18n.resolvedLanguage)}</span>{' '}
                  <span className="text-muted">{t(interval === 'year' ? 'billing.per_year' : 'billing.per_month')}</span>
                </p>
                <p className="small text-muted">
                  {monthly !== null ? t('billing.per_month_equivalent', { price: formatMoney(monthly, currency, i18n.resolvedLanguage) }) : ' '}
                </p>
                {plan.trial_days > 0 && <p className={styles.trial}><Icon name="sparkles" /> {t('billing.trial', { days: plan.trial_days })}</p>}
                <p>{t(`pricing.plans.${plan.id}.summary`, { defaultValue: '' })}</p>
                <div className={styles.action}>{action(plan)}</div>
              </section>
            </div>
          );
        })}
      </div>

      <h2 className="h4 mt-5">{t('billing.compare')}</h2>
      <div className="table-responsive">
        <table className={`table ${styles.table}`}>
          <caption className="visually-hidden">{t('billing.compare')}</caption>
          <thead>
            <tr>
              <th scope="col">{t('billing.feature')}</th>
              {columns.map((plan) => (
                <th key={plan.id} scope="col" className={isSoon(plan) ? `${styles.soonCol} ${styles.soonHead}` : undefined}>
                  {planName(plan)}
                  {isSoon(plan) && <span className={styles.soonText}>{t('billing.coming_soon')}</span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {FEATURE_ROWS.map((key, row) => (
              <tr key={key}>
                <th scope="row">{featureName(key)}</th>
                {columns.map((plan) => (
                  <td key={plan.id} className={isSoon(plan) ? `${styles.soonCol} ${row === FEATURE_ROWS.length - 1 ? styles.soonFoot : ''}` : undefined}>
                    <Cell grant={plan.features?.[key]} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small text-muted">{t('billing.footnote')}</p>

      {chosen && (
        <CheckoutDialog plan={chosen} interval={interval} currency={currency}
          amount={priceOf(chosen, interval, currency)} onClose={() => setChosen(null)} />
      )}
    </article>
  );
}
