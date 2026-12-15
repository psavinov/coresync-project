import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { createCheckoutAPICall, createPortalAPICall, getPlansAPICall, getSubscriptionAPICall } from '../../util/api/billing.api';
import PricingPage from '../../billing/PricingPage';
import SubscriptionSettings, { renewalKey } from '../../billing/SubscriptionSettings';
import CheckoutSuccess, { POLL_LIMIT_MS } from '../../billing/CheckoutSuccess';
import { redirect } from '../../billing/CheckoutDialog';
import { formatMoney, preferredCurrency, priceOf } from '../../billing/money';
import { useUpgrade } from '../../billing/useUpgrade';
import { useSalesOpen } from '../../billing/useSalesOpen';
import { PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../billing/useSalesOpen', () => ({ useSalesOpen: vi.fn(() => true) }));
vi.mock('../../util/api/billing.api', () => ({
  getPlansAPICall: vi.fn(), createCheckoutAPICall: vi.fn(), createPortalAPICall: vi.fn(), getSubscriptionAPICall: vi.fn(),
}));

const FEATURES = {
  free: { 'values.max': { limit: 10 }, 'reports.compare': { enabled: false }, 'ai.requests_per_day': { limit: 0 } },
  advanced: { 'values.max': { limit: 25 }, 'reports.compare': { enabled: true }, 'ai.requests_per_day': { limit: 3 } },
  premium: { 'values.max': { limit: null }, 'reports.compare': { enabled: true }, 'ai.requests_per_day': { limit: 20 } },
};
const PLANS = {
  available: true, primary_currency: 'eur', currencies: ['eur', 'usd'], intervals: ['month', 'year'], vat_included: true,
  free: { id: 'free', name: 'Free', features: FEATURES.free },
  plans: [
    { id: 'advanced', role: 'advanced', name: 'Advanced', rank: 1, trial_days: 0, features: FEATURES.advanced,
      prices: { month: { amounts: { eur: 299, usd: 299 } }, year: { amounts: { eur: 2999, usd: 2999 } } } },
    { id: 'premium', role: 'premium', name: 'Premium', rank: 2, trial_days: 14, features: FEATURES.premium,
      prices: { month: { amounts: { eur: 799, usd: 799 } }, year: { amounts: { eur: 7999, usd: 7999 } } } },
  ],
};
const NONE = { status: 'none', plan: null, has_billing_account: false };
const refreshEntitlements = vi.fn();

function signedIn(entitlements = { plan: 'free', plan_name: 'Free', roles: ['free'] }) {
  useAuth.mockReturnValue({ profile: PROFILE, initializing: false, entitlements, refreshEntitlements });
}

function renderAt(element, path = '/pricing') {
  return render(<MemoryRouter initialEntries={[path]}>{element}</MemoryRouter>);
}

beforeEach(() => {
  signedIn();
  getPlansAPICall.mockResolvedValue(PLANS);
  getSubscriptionAPICall.mockResolvedValue(NONE);
  createCheckoutAPICall.mockResolvedValue({ url: 'https://checkout.stripe.com/c/pay/cs_1', id: 'cs_1' });
  createPortalAPICall.mockResolvedValue({ url: 'https://billing.stripe.com/p/session/1' });
  vi.spyOn(redirect, 'to').mockImplementation(() => {});
});
afterEach(() => vi.useRealTimers());

describe('money (plan 10)', () => {
  test('formats minor units, picks a currency and a price', () => {
    expect(formatMoney(299, 'eur', 'en')).toBe('€2.99');
    expect(formatMoney(0, 'usd', 'en')).toBe('$0');
    expect(formatMoney(2999, 'eur', 'es')).toMatch(/29,99\s€/);
    expect(preferredCurrency('en-US')).toBe('usd');
    expect(preferredCurrency('es-ES')).toBe('eur');
    expect(priceOf(PLANS.plans[1], 'year', 'usd')).toBe(7999);
    expect(priceOf(PLANS.plans[1], 'week', 'usd')).toBeNull();
  });
});

describe('pricing page (E-10.11)', () => {
  test('three plans with VAT-inclusive prices, a yearly switch and a feature table', async () => {
    const { container } = renderAt(<PricingPage />, '/pricing?currency=eur');
    const premium = within(await screen.findByTestId('pricing-premium'));
    expect(premium.getByText('€7.99')).toBeInTheDocument();
    expect(premium.getByText('14-day free trial')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Yearly' }));
    expect(premium.getByText('€79.99')).toBeInTheDocument();
    expect(premium.getByText("That's €6.67 a month")).toBeInTheDocument();
    expect(screen.getByText('2 months free')).toBeInTheDocument();
    const row = screen.getByRole('row', { name: /^Values/ });
    expect(within(row).getAllByRole('cell').map((c) => c.textContent)).toEqual(['10', '25', 'Unlimited']);
    expect(within(screen.getByRole('row', { name: /^AI drafts per day/ })).getAllByLabelText('Not included')).toHaveLength(1);
    expect(within(screen.getByTestId('pricing-free')).getByText('Your plan')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  test('choosing a plan goes to Stripe Checkout; starting within the withdrawal period is optional (B-097)', async () => {
    renderAt(<PricingPage />, '/pricing?currency=usd');
    fireEvent.click(await screen.findByRole('button', { name: 'Choose Advanced' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('$2.99')).toBeInTheDocument();
    const box = within(dialog).getByLabelText(/Start my plan within the 14-day withdrawal period/);
    expect(box).not.toBeChecked();
    expect(within(dialog).getByText(/full refund/)).toBeInTheDocument();
    expect(within(dialog).queryByText(/lose the 14-day right/)).toBeNull();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Continue to payment' }));      // unticked: no error
    await waitFor(() => expect(redirect.to).toHaveBeenCalledWith('https://checkout.stripe.com/c/pay/cs_1'));
    expect(within(dialog).queryByRole('alert')).toBeNull();
    expect(createCheckoutAPICall).toHaveBeenLastCalledWith({ plan: 'advanced', interval: 'month', currency: 'usd',
      immediate_start: false }, PROFILE.token);
  });

  test('ticking the box and a discount code are sent along', async () => {
    renderAt(<PricingPage />, '/pricing?currency=usd');
    fireEvent.click(await screen.findByRole('button', { name: 'Choose Advanced' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.click(within(dialog).getByLabelText(/Start my plan within the 14-day withdrawal period/));
    fireEvent.click(within(dialog).getByRole('button', { name: 'Have a discount code?' }));
    fireEvent.change(within(dialog).getByLabelText('Discount code'), { target: { value: ' STUDENT ' } });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Continue to payment' }));
    await waitFor(() => expect(redirect.to).toHaveBeenCalled());
    expect(createCheckoutAPICall).toHaveBeenLastCalledWith({ plan: 'advanced', interval: 'month', currency: 'usd',
      immediate_start: true, coupon: 'STUDENT' }, PROFILE.token);
  });

  test('an upgrade link opens the preselected plan; errors show in the dialog', async () => {
    createCheckoutAPICall.mockRejectedValue(new Error('Payments aren’t available right now.'));
    renderAt(<PricingPage />, '/pricing?plan=premium&interval=year');
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByRole('heading', { name: 'Upgrade to Premium' })).toBeInTheDocument();
    expect(within(dialog).getByText(/Free for the first 14 days/)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Continue to payment' }));
    expect(await within(dialog).findByRole('alert')).toHaveTextContent('Payments aren’t available right now.');
    expect(redirect.to).not.toHaveBeenCalled();
  });

  test('subscribers manage billing instead of buying twice; signed-out visitors are sent to log in', async () => {
    signedIn({ plan: 'advanced', plan_name: 'Advanced', roles: ['advanced'] });
    getSubscriptionAPICall.mockResolvedValue({ status: 'active', plan: 'advanced', has_billing_account: true });
    const { unmount } = renderAt(<PricingPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Switch to Premium' }));
    await waitFor(() => expect(redirect.to).toHaveBeenCalledWith('https://billing.stripe.com/p/session/1'));
    expect(within(screen.getByTestId('pricing-advanced')).getByRole('button', { name: 'Manage billing' })).toBeInTheDocument();
    unmount();
    useAuth.mockReturnValue({ profile: null, initializing: false, entitlements: null });
    renderAt(<PricingPage />);
    expect(await screen.findByRole('button', { name: 'Start free' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try Premium free for 14 days' })).toBeInTheDocument();
  });

  test('not on sale yet (beta): prices stay, paid plans say "Coming soon!" with no button; a cancelled checkout', async () => {
    getPlansAPICall.mockResolvedValue({ ...PLANS, enabled: false, available: false });
    const { container } = renderAt(<PricingPage />, '/pricing?checkout=cancelled&plan=advanced&currency=eur');
    expect(await screen.findByText("Paid plans aren't on sale yet. Start free today.")).toBeInTheDocument();
    expect(screen.getByText("Checkout was cancelled: you haven't been charged.")).toBeInTheDocument();
    for (const id of ['advanced', 'premium']) {
      const card = within(screen.getByTestId(`pricing-${id}`));
      expect(card.getByText('Coming soon!')).toBeInTheDocument();
      expect(card.getByText(id === 'advanced' ? '€2.99' : '€7.99')).toBeInTheDocument();
      expect(card.queryByRole('button')).toBeNull();
    }
    expect(within(screen.getByTestId('pricing-free')).queryByText('Coming soon!')).toBeNull();
    const heads = screen.getAllByRole('columnheader').map((th) => th.textContent);
    expect(heads).toEqual(['Feature', 'Free', 'AdvancedComing soon!', 'PremiumComing soon!']);
    expect(screen.queryByRole('dialog')).toBeNull();                 // ?plan= doesn't open a checkout either
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('Settings › Subscription (E-10.13)', () => {
  const BASE = { plan: 'premium', plan_name: 'Premium', interval: 'month', currency: 'eur', amount: 799,
    current_period_end: '2027-01-14T12:00:00Z', trial_end: null, cancel_at: null, cancel_at_period_end: false,
    role_active: true, has_billing_account: true };

  test.each([
    ['active', {}, /Renews on/],
    ['trialing', { trial_end: '2026-12-28T12:00:00Z' }, /Free trial until/],
    ['past_due', {}, /stays on until/],
    ['active', { cancel_at_period_end: true }, /Cancelled: your plan ends on/],
  ])('%s %o', async (status, extra, line) => {
    getSubscriptionAPICall.mockResolvedValue({ ...BASE, status, ...extra });
    renderAt(<SubscriptionSettings />, '/settings/subscription');
    expect(await screen.findByText(line)).toBeInTheDocument();
    expect(screen.getByText('Premium')).toBeInTheDocument();
    expect(screen.getByText('€7.99 a month')).toBeInTheDocument();
    expect(Boolean(screen.queryByTestId('past-due-banner'))).toBe(status === 'past_due');
  });

  test('canceled shows it ended; Manage billing opens the portal', async () => {
    getSubscriptionAPICall.mockResolvedValue({ ...BASE, status: 'canceled' });
    renderAt(<SubscriptionSettings />, '/settings/subscription');
    expect(await screen.findByText('Your paid plan has ended.')).toBeInTheDocument();
    expect(screen.getByText('Cancelled')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Upgrade your plan' })).toHaveAttribute('href', '/pricing');
    fireEvent.click(screen.getByRole('button', { name: 'Manage billing' }));
    await waitFor(() => expect(redirect.to).toHaveBeenCalledWith('https://billing.stripe.com/p/session/1'));
  });

  test('beta: no upgrade or Manage billing button, a "coming soon" pitch and the plan comparison', async () => {
    useSalesOpen.mockReturnValue(false);
    getSubscriptionAPICall.mockResolvedValue({ ...BASE, status: 'canceled' });
    renderAt(<SubscriptionSettings />, '/settings/subscription');
    expect(await screen.findByText('Your paid plan has ended.')).toBeInTheDocument();
    expect(screen.getByTestId('upgrade-pitch')).toHaveTextContent('Advanced and Premium are coming soon');
    expect(screen.queryByRole('link', { name: 'Upgrade your plan' })).toBeNull();
    expect(screen.getByRole('link', { name: 'Compare plans' })).toHaveAttribute('href', '/pricing');
    expect(screen.queryByRole('button', { name: 'Manage billing' })).toBeNull();
    useSalesOpen.mockReturnValue(true);
  });

  test('no subscription: the free plan, an upgrade pitch and button, no portal', async () => {
    renderAt(<SubscriptionSettings />, '/settings/subscription');
    expect(await screen.findByText('Free')).toBeInTheDocument();
    expect(screen.getByTestId('upgrade-pitch')).toHaveTextContent(/14-day free trial/);
    expect(screen.getByRole('link', { name: 'Upgrade your plan' })).toHaveAttribute('href', '/pricing');
    expect(screen.queryByRole('button', { name: 'Manage billing' })).toBeNull();
    expect(renewalKey({ status: 'trialing', cancel_at_period_end: true })).toBe('subscription.trial_ends_cancel');
  });
});

describe('after checkout (E-10.14)', () => {
  test('polls until the webhook made the plan active, then refreshes entitlements', async () => {
    getSubscriptionAPICall
      .mockResolvedValueOnce({ status: 'none', plan: null, has_billing_account: true })
      .mockResolvedValue({ status: 'active', plan: 'premium', plan_name: 'Premium', role_active: true, has_billing_account: true });
    renderAt(<CheckoutSuccess />, '/billing/success?session_id=cs_1');
    expect(screen.getByText('Confirming your payment…')).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: /Welcome to Premium/ }, { timeout: 3000 })).toBeInTheDocument();
    expect(refreshEntitlements).toHaveBeenCalled();
    expect(getSubscriptionAPICall).toHaveBeenCalledTimes(2);
  });

  test('a slow webhook gets an honest message, never a granted plan', async () => {
    vi.useFakeTimers();
    refreshEntitlements.mockClear();
    getSubscriptionAPICall.mockResolvedValue({ status: 'none', plan: null, has_billing_account: true });
    renderAt(<CheckoutSuccess />, '/billing/success');
    await act(async () => { await vi.advanceTimersByTimeAsync(POLL_LIMIT_MS + 1500); });
    expect(screen.getByText(/We've got your payment/)).toBeInTheDocument();
    expect(refreshEntitlements).not.toHaveBeenCalled();
  });
});

describe('ways to upgrade (plan 10)', () => {
  function Probe() {
    const upgrade = useUpgrade();
    return <span data-testid="probe">{upgrade ? `${upgrade.free}:${upgrade.to}:${upgrade.planName}` : 'none'}</span>;
  }

  test('free users are pointed to the plans page, paying users to their subscription, visitors nowhere', () => {
    const { unmount } = renderAt(<Probe />, '/app');
    expect(screen.getByTestId('probe')).toHaveTextContent('true:/pricing:Free');
    unmount();
    signedIn({ plan: 'premium', plan_name: 'Premium', roles: ['premium'] });
    const second = renderAt(<Probe />, '/app');
    expect(screen.getByTestId('probe')).toHaveTextContent('false:/settings/subscription:Premium');
    second.unmount();
    useAuth.mockReturnValue({ profile: null, entitlements: null });
    render(<Probe />);
    expect(screen.getByTestId('probe')).toHaveTextContent('none');
  });
});

describe('upgrade wherever a plan limits something (plan 10)', () => {
  const UPGRADES = {
    'reports.auto_weekly': { plan: 'advanced', plan_name: 'Advanced' },
    'reports.history.max_snapshots': { plan: 'advanced', plan_name: 'Advanced', limit: 52 },
  };

  test('report history: free shows the weekly report upgrade as a button; Advanced the saved-report limit', async () => {
    const { HistoryPlanNote } = await import('../../report/ReportHistory');
    signedIn({ plan: 'free', plan_name: 'Free', features: { 'reports.auto_weekly': false, 'reports.history.max_snapshots': 4 },
      upgrades: UPGRADES });
    const { unmount } = renderAt(<HistoryPlanNote />, '/app/report/history');
    expect(screen.getByRole('note')).toHaveTextContent('The automatic weekly report: available on Advanced.');
    expect(screen.getByRole('link', { name: 'Upgrade to Advanced' })).toHaveAttribute('href', '/pricing?plan=advanced');
    expect(screen.getByRole('link', { name: 'Upgrade to Advanced' })).toHaveClass('btn', 'btn-dawn');
    unmount();
    signedIn({ plan: 'advanced', plan_name: 'Advanced', features: { 'reports.auto_weekly': true, 'reports.history.max_snapshots': 52 },
      upgrades: { 'reports.history.max_snapshots': { plan: 'premium', plan_name: 'Premium', limit: null } } });
    const second = renderAt(<HistoryPlanNote />, '/app/report/history');
    expect(screen.getByRole('note')).toHaveTextContent('Saved reports: up to 52 on your plan. Premium: no limit.');
    second.unmount();
    signedIn({ plan: 'premium', plan_name: 'Premium', features: { 'reports.auto_weekly': true, 'reports.history.max_snapshots': null },
      upgrades: {} });
    renderAt(<HistoryPlanNote />, '/app/report/history');
    expect(screen.queryByRole('note')).toBeNull();
  });

  test('a plan change in the inbox opens Settings › Subscription', async () => {
    const { linkFor } = await import('../../components/InboxPopover');
    expect(linkFor({ type: 'system.notice', i18n: { code: 'ROLE_CHANGED' } })).toBe('/settings/subscription');
    expect(linkFor({ type: 'system.notice', i18n: { code: 'OTHER' } })).toBe('/settings');
  });
});
