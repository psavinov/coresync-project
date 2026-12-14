import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Alert from 'react-bootstrap/Alert';
import Button from '../components/common/Button';
import { useAuth } from '../context/AuthContext';
import { createCheckoutAPICall } from '../util/api/billing.api';
import { formatMoney } from './money';

/** Leave the app for Stripe's hosted page (a function so tests can replace it). */
export const redirect = { to: (url) => window.location.assign(url) };

/**
 * E-10.06: confirm the plan, agree that it starts right away (the EU 14-day withdrawal right ends once it does),
 * optionally enter a code, then go to Stripe Checkout. Nothing changes here until Stripe confirms the payment.
 */
export default function CheckoutDialog({ plan, interval, currency, amount, onClose }) {
  const { t, i18n } = useTranslation('landing');
  const { profile } = useAuth();
  const [waiver, setWaiver] = useState(false);
  const [coupon, setCoupon] = useState('');
  const [showCoupon, setShowCoupon] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const price = formatMoney(amount, currency, i18n.resolvedLanguage);

  const submit = (event) => {
    event.preventDefault();
    if (!waiver) {
      setError(t('billing.checkout.waiver_required'));
      return;
    }
    setBusy(true);
    setError('');
    createCheckoutAPICall({ plan: plan.id, interval, currency, withdrawal_waiver: true,
      ...(coupon.trim() ? { coupon: coupon.trim() } : {}) }, profile.token)
      .then(({ url }) => redirect.to(url))
      .catch((err) => { setBusy(false); setError(err?.message || t('billing.checkout.failed')); });
  };

  return (
    <Modal show onHide={busy ? undefined : onClose} centered aria-labelledby="checkout-title">
      <Form onSubmit={submit} noValidate>
        <Modal.Header closeButton={!busy} closeLabel={t('common:action.close')}>
          <Modal.Title as="h2" id="checkout-title" className="h5">
            {t('billing.checkout.title', { plan: t(`pricing.plans.${plan.id}.name`, { defaultValue: plan.name }) })}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {error && <Alert variant="danger" role="alert">{error}</Alert>}
          <p className="mb-2">
            <strong>{price}</strong> {t(interval === 'year' ? 'billing.per_year' : 'billing.per_month')}
            <span className="text-muted ms-2">{t('billing.vat_included')}</span>
          </p>
          {plan.trial_days > 0 && <p className="mb-2">{t('billing.checkout.trial', { days: plan.trial_days })}</p>}
          <p className="text-muted small">{t('billing.checkout.next')}</p>
          <Form.Check id="checkout-waiver" className="mb-3">
            <Form.Check.Input type="checkbox" checked={waiver} onChange={(e) => { setWaiver(e.target.checked); setError(''); }}
              aria-describedby="checkout-waiver-help" />
            <Form.Check.Label>{t('billing.checkout.waiver')}</Form.Check.Label>
            <Form.Text id="checkout-waiver-help" className="d-block" muted>{t('billing.checkout.waiver_help')}</Form.Text>
          </Form.Check>
          {showCoupon ? (
            <Form.Group controlId="checkout-coupon">
              <Form.Label>{t('billing.checkout.coupon')}</Form.Label>
              <Form.Control value={coupon} maxLength={64} autoComplete="off" onChange={(e) => setCoupon(e.target.value)} />
              <Form.Text muted>{t('billing.checkout.coupon_help')}</Form.Text>
            </Form.Group>
          ) : (
            <Button variant="link" size="sm" className="p-0" onClick={() => setShowCoupon(true)}>
              {t('billing.checkout.have_coupon')}
            </Button>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="ghost" onClick={onClose} disabled={busy}>{t('common:action.cancel')}</Button>
          <Button variant="primary" type="submit" loading={busy}>{t('billing.checkout.continue')}</Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
