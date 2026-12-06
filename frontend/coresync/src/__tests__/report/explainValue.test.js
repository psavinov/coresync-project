import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ExplainValue from '../../report/ExplainValue';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as analytics from '../../analytics/client';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));

const HEALTH = { ...VALUE, _id: 'v2', title: 'Health' };
const ON = { features: { 'ai.requests_per_day': 20 }, flags: { ai_kill_switch: false }, upgrades: {} };
const DRAFT = {
  use_case: 'report_explanation', kind: 'draft', label: 'ai_suggestion',
  output: { value_id: 'v2', status: 'needs_attention', text: '“Health” is 50% of what matters to you but gets 20% of your effort.',
    facts: ['Importance: weight 5, 50% of the total', 'Last 4 weeks: 3 of 12 planned check-ins done'] },
};

const signIn = (profile = { ...PROFILE, ai_opt_in: true }, entitlements = ON) => useAuth.mockReturnValue({ profile, entitlements });

describe('Explain on report value cards (I-16.08)', () => {
  test('asks for the explanation and shows it with the AI label and the user’s numbers', async () => {
    signIn();
    fetch.mockReturnValue(jsonResponse(DRAFT));
    const { container } = render(<ExplainValue value={HEALTH} />);
    userEvent.click(screen.getByRole('button', { name: 'Explain: Health' }));
    expect(await screen.findByText(/gets 20% of your effort/)).toBeInTheDocument();
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'report_explanation' });
    expect(screen.getByText('Last 4 weeks: 3 of 12 planned check-ins done')).toBeInTheDocument();
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/users/u1/ai/report-explanation');
    expect(JSON.parse(init.body)).toEqual({ value_id: 'v2' });
    expect(await axeViolations(container)).toEqual([]);
    userEvent.click(screen.getByRole('button', { name: 'Hide explanation' }));
    expect(screen.queryByText(/gets 20% of your effort/)).not.toBeInTheDocument();
  });

  test('hidden without opt-in, on the free plan, or with the kill switch on', () => {
    signIn(PROFILE);
    const { rerender, container } = render(<ExplainValue value={HEALTH} />);
    expect(container).toBeEmptyDOMElement();
    signIn({ ...PROFILE, ai_opt_in: true }, { ...ON, features: { 'ai.requests_per_day': 0 } });
    rerender(<ExplainValue value={HEALTH} />);
    expect(container).toBeEmptyDOMElement();
    signIn({ ...PROFILE, ai_opt_in: true }, { ...ON, flags: { ai_kill_switch: true } });
    rerender(<ExplainValue value={HEALTH} />);
    expect(container).toBeEmptyDOMElement();
  });

  test('errors: unavailable as a message, the daily limit as an upgrade prompt', async () => {
    signIn();
    fetch.mockReturnValueOnce(jsonResponse({ code: 'AI_UNAVAILABLE', message: 'x' }, { ok: false, status: 503 }));
    render(<ExplainValue value={HEALTH} />);
    userEvent.click(screen.getByRole('button', { name: 'Explain: Health' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No AI suggestion is available right now.');
    fetch.mockReturnValueOnce(jsonResponse({ code: 'LIMIT_REACHED', feature: 'ai.requests_per_day', limit: 3,
      resets_at: '2026-12-07T00:00:00Z', upgrade: { plan: 'premium', plan_name: 'Premium', limit: 20 } }, { ok: false, status: 403 }));
    userEvent.click(screen.getByRole('button', { name: 'Explain: Health' }));
    await waitFor(() => expect(screen.getByRole('note')).toHaveTextContent('AI drafts per day'));
  });

  test('a resources answer shows the support card instead of an explanation', async () => {
    signIn();
    fetch.mockReturnValue(jsonResponse({ kind: 'resources', output: { message: 'Please reach out.', resources: [] } }));
    render(<ExplainValue value={HEALTH} />);
    userEvent.click(screen.getByRole('button', { name: 'Explain: Health' }));
    expect(await screen.findByText('Please reach out.')).toBeInTheDocument();
    expect(screen.queryByText('AI suggestion')).not.toBeInTheDocument();
  });
});
