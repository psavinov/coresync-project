import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AiSettings from '../../components/ai/AiSettings';
import AiLabel from '../../components/ai/AiLabel';
import AiResult from '../../components/ai/AiResult';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const ENTITLEMENTS = { features: { 'ai.requests_per_day': 20 }, flags: { ai_kill_switch: false }, upgrades: {} };

describe('AI opt-in (I-16.05)', () => {
  test('off by default; turning it on records an ai_suggestions consent', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, setProfile, entitlements: ENTITLEMENTS });
    fetch.mockReturnValue(jsonResponse({ kind: 'ai_suggestions', granted: true }, { status: 201 }));
    render(<AiSettings />);
    const toggle = screen.getByLabelText('Get AI suggestions');
    expect(toggle).not.toBeChecked();
    expect(screen.getByText(/never uses your name, email, birthday or location/)).toBeInTheDocument();
    userEvent.click(toggle);
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...PROFILE, ai_opt_in: true }));
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ kind: 'ai_suggestions', granted: true, source: 'settings' });
    expect(await screen.findByText('Saved.')).toBeInTheDocument();
  });

  test('one click turns it off', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, setProfile, entitlements: ENTITLEMENTS });
    fetch.mockReturnValue(jsonResponse({ kind: 'ai_suggestions', granted: false }, { status: 201 }));
    render(<AiSettings />);
    const toggle = screen.getByLabelText('Get AI suggestions');
    expect(toggle).toBeChecked();
    userEvent.click(toggle);
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...PROFILE, ai_opt_in: false }));
  });

  test('free plan sees the upgrade hint; a paused kill switch is explained', () => {
    useAuth.mockReturnValue({
      profile: PROFILE, setProfile: vi.fn(),
      entitlements: { features: { 'ai.requests_per_day': 0 }, flags: { ai_kill_switch: true },
        upgrades: { 'ai.requests_per_day': { plan: 'advanced', plan_name: 'Advanced', limit: 3 } } },
    });
    render(<AiSettings />);
    expect(screen.getByRole('note')).toHaveTextContent('AI drafts per day: up to 0 on your plan. Advanced: up to 3.');
    expect(screen.getByText(/paused for everyone/)).toBeInTheDocument();
  });

  test('[B-073] paid plans see their daily allowance; Free shows only the upgrade note', () => {
    const as = (n) => useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn(),
      entitlements: { features: { 'ai.requests_per_day': n }, flags: {}, upgrades: {} } });
    as(3);
    const { unmount } = render(<AiSettings />);
    expect(screen.getByText('Up to 3 AI drafts per day on your plan.')).toBeInTheDocument();
    unmount();
    as(1);
    const second = render(<AiSettings />);
    expect(screen.getByText('Up to 1 AI draft per day on your plan.')).toBeInTheDocument();
    second.unmount();
    as(0);
    render(<AiSettings />);
    expect(screen.queryByText(/per day on your plan\.$/)).toBeNull();
  });

  test('renders nothing when logged out', () => {
    useAuth.mockReturnValue({ profile: null, setProfile: vi.fn() });
    const { container } = render(<AiSettings />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe('AI label and result frame (I-16.05)', () => {
  test('every draft carries the "AI suggestion" label with a data disclosure', async () => {
    const { container } = render(
      <AiResult result={{ kind: 'draft', label: 'ai_suggestion', output: {} }}><p>Draft body</p></AiResult>,
    );
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(screen.getByText(/nothing changes until you accept it/)).toBeInTheDocument();
    expect(screen.getByText('Draft body')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  test('a resources answer is a calm card with helplines, not the draft', () => {
    render(
      <AiResult result={{ kind: 'resources', output: { message: 'You deserve support.',
        resources: [{ name: 'Find A Helpline', contact: 'https://findahelpline.com' }, { name: 'Samaritans', contact: '116 123' }] } }}>
        <p>Draft body</p>
      </AiResult>,
    );
    expect(screen.getByRole('region', { name: 'Support resources' })).toHaveTextContent('You deserve support.');
    expect(screen.getByRole('link', { name: '116 123' })).toHaveAttribute('href', 'tel:116123');
    expect(screen.queryByText('Draft body')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  test('AiLabel alone', () => {
    render(<AiLabel />);
    expect(screen.getByText('AI suggestion').closest('details')).toBeInTheDocument();
  });
});
