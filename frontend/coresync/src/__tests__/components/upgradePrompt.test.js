import { render, screen } from '@testing-library/react';
import UpgradePrompt from '../../components/common/UpgradePrompt';
import { useAuth } from '../../context/AuthContext';
import { useSalesOpen } from '../../billing/useSalesOpen';
import i18n from '../../i18n';
import { ApiError, request } from '../../util/api/client';
import { planMessage, toUserMessage } from '../../util/api/errorMessages';
import { jsonResponse, PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../billing/useSalesOpen', () => ({ useSalesOpen: vi.fn(() => true) }));

const UPGRADES = {
  'reports.compare': { plan: 'advanced', plan_name: 'Advanced' },
  'values.max': { plan: 'advanced', plan_name: 'Advanced', limit: 25 },
};

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: {}, upgrades: UPGRADES } }));
afterEach(() => i18n.changeLanguage('en'));

describe('plan messages (I-07.13)', () => {
  test('feature not on the plan, with and without a plan that has it', () => {
    expect(planMessage({ code: 'FEATURE_NOT_AVAILABLE', feature: 'reports.compare', upgrade: UPGRADES['reports.compare'] }))
      .toBe('Comparing reports: available on Advanced.');
    expect(planMessage({ code: 'FEATURE_NOT_AVAILABLE', feature: 'suggestions.ai', upgrade: null }))
      .toBe('AI suggestions: not included in your plan.');
    expect(planMessage({ code: 'FEATURE_NOT_AVAILABLE', feature: 'brand.new', upgrade: null }))
      .toBe('This feature: not included in your plan.');
  });

  test('limits: totals, rates with their reset time, and the next plan', () => {
    expect(planMessage({ code: 'LIMIT_REACHED', feature: 'values.max', limit: 10, resets_at: null, upgrade: UPGRADES['values.max'] }))
      .toBe('Values: up to 10 on your plan. Advanced: up to 25.');
    expect(planMessage({ code: 'LIMIT_REACHED', feature: 'values.max', limit: 25, upgrade: { plan: 'premium', plan_name: 'Premium', limit: null } }))
      .toBe('Values: up to 25 on your plan. Premium: no limit.');
    expect(planMessage({ code: 'LIMIT_REACHED', feature: 'suggestions.requests_per_day', limit: 50,
      resets_at: '2026-12-04T00:00:00+00:00', upgrade: null })).toMatch(/^Suggestion requests per day: you’ve used all 50 for now\. More from .*2026/);
    expect(planMessage({ code: 'NOT_FOUND' })).toBeNull();
  });

  test('localized, including plan names', async () => {
    await i18n.changeLanguage('ru');
    expect(planMessage({ code: 'FEATURE_NOT_AVAILABLE', feature: 'reports.compare', upgrade: UPGRADES['reports.compare'] }))
      .toBe('Сравнение отчётов: доступно на тарифе «Расширенный».');
    await i18n.changeLanguage('es');
    expect(planMessage({ code: 'LIMIT_REACHED', feature: 'values.max', limit: 10, upgrade: UPGRADES['values.max'] }))
      .toBe('Valores: hasta 10 en tu plan. Avanzado: hasta 25.');
  });

  test('every API error with these codes gets the plan message, never a generic one', async () => {
    expect(toUserMessage({ code: 'LIMIT_REACHED', feature: 'values.max', limit: 10, upgrade: null }, 'x'))
      .toBe('Values: up to 10 on your plan.');
    global.fetch = vi.fn(() => jsonResponse({ code: 'FEATURE_NOT_AVAILABLE', error: 'Forbidden', message: 'English',
      feature: 'suggestions.actions', upgrade: { plan: 'advanced', plan_name: 'Advanced' } }, { ok: false, status: 403 }));
    const error = await request('GET', '/x', { token: 't' }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe('Action ideas: available on Advanced.');
    expect(error.body.upgrade.plan).toBe('advanced');
  });
});

describe('<UpgradePrompt>', () => {
  test('feature hint from the entitlements, with a link to that plan\'s checkout (E-10.12)', async () => {
    const { container } = render(<UpgradePrompt feature="reports.compare" />);
    const note = screen.getByRole('note');
    expect(note).toHaveTextContent('Comparing reports: available on Advanced.');
    expect(screen.getByRole('link', { name: 'Upgrade to Advanced' })).toHaveAttribute('href', '/pricing?plan=advanced');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('beta (paid plans not on sale): no upgrade button, the plan comparison link instead', () => {
    useSalesOpen.mockReturnValueOnce(false);
    render(<UpgradePrompt feature="reports.compare" />);
    expect(screen.getByRole('note')).toHaveTextContent('Comparing reports: available on Advanced.');
    expect(screen.queryByRole('link', { name: 'Upgrade to Advanced' })).toBeNull();
    expect(screen.getByRole('link', { name: 'See what each plan includes' })).toHaveAttribute('target', '_blank');
  });

  test('a limit, a 403 body, and a feature no plan offers', () => {
    const { unmount } = render(<UpgradePrompt feature="values.max" limit={10} />);
    expect(screen.getByRole('note')).toHaveTextContent('Values: up to 10 on your plan. Advanced: up to 25.');
    unmount();
    const r2 = render(<UpgradePrompt error={{ code: 'FEATURE_NOT_AVAILABLE', feature: 'social.chat', upgrade: null }} />);
    expect(screen.getByRole('note')).toHaveTextContent('Chat: not included in your plan.');
    expect(screen.getByRole('link', { name: 'See what each plan includes' })).toHaveAttribute('href', '/help/plans');
    r2.unmount();
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: null });
    render(<UpgradePrompt feature="suggestions.ai" />);
    expect(screen.getByRole('note')).toHaveTextContent('AI suggestions: not included in your plan.');
  });
});
