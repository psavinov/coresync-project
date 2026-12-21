import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import TodayCoach, { movedTimes } from '../../components/ai/TodayCoach';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import * as analytics from '../../analytics/client';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));

const ON = { features: { 'ai.requests_per_day': 10, 'ai.coaching': true }, flags: { ai_kill_switch: false, ai_coaching: true }, upgrades: {} };
const WALK = { version: 3, start_date: '2026-10-01T07:00:00', end_date: '2027-06-01T07:30:00', repeat: true,
  repeat_rule: 'daily', goal_id: 'g1', summary: 'Evening walk' };
const DRAFTS = {
  use_case: 'reschedule', kind: 'draft', label: 'ai_suggestion',
  output: { items: [
    { action_id: 'a1', kind: 'time', to_time: '19:30', to_weekday: null,
      text: 'You usually check in on “Evening walk” around 19:30, not 07:00. Move it to 19:30?' },
    { action_id: 'a2', kind: 'weekday', to_time: null, to_weekday: 3,
      text: '“Long run” falls on Monday, your hardest day lately (12% done). Thursday goes best (88%).' },
  ] },
  actions: { a1: WALK, a2: { ...WALK, summary: 'Long run', goal_id: 'g2', repeat_rule: 'weekly' } },
};

const renderCoach = () => render(<MemoryRouter><TodayCoach /></MemoryRouter>, { wrapper: FeedbackProvider });
const call = (n) => ({ url: fetch.mock.calls[n][0], method: fetch.mock.calls[n][1]?.method || 'GET',
  body: fetch.mock.calls[n][1]?.body && JSON.parse(fetch.mock.calls[n][1].body), headers: fetch.mock.calls[n][1]?.headers });

beforeEach(() => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: ON });
});

describe('movedTimes (I-16.13)', () => {
  test('keeps the days and the length, moves the time', () => {
    expect(movedTimes(WALK, '19:30')).toEqual({ start_date: '2026-10-01T19:30:00', end_date: '2027-06-01T20:00:00' });
    expect(movedTimes({ start_date: '2026-12-01T21:00:00', end_date: '2026-12-01T22:30:00' }, '23:00'))
      .toEqual({ start_date: '2026-12-01T23:00:00', end_date: '2026-12-01T23:59:00' });   // capped at 23:59
    expect(movedTimes({ start_date: '2026-12-01T21:00:00' }, '08:15')).toEqual({ start_date: '2026-12-01T08:15:00' });
  });
});

describe('Coach on Today (I-16.13)', () => {
  test('shows the drafts as an AI suggestion; "Move" patches the times with If-Match', async () => {
    fetch.mockReturnValueOnce(jsonResponse(DRAFTS)).mockReturnValueOnce(jsonResponse({ _id: 'a1' }));
    renderCoach();
    expect(await screen.findByRole('heading', { name: 'Coach' })).toBeInTheDocument();
    expect(call(0).url).toBe('http://api.test/api/v1/users/u1/ai/reschedule');
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(screen.getByText(/around 19:30, not 07:00/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Change the day' })).toHaveAttribute('href', '/app/goals/g2');
    await waitFor(() => expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'reschedule' }));

    userEvent.click(screen.getByRole('button', { name: 'Move “Evening walk” to 19:30' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    const patch = call(1);
    expect(patch.method).toBe('PATCH');
    expect(patch.url).toBe('http://api.test/api/v1/users/u1/actions/a1');
    expect(patch.body).toEqual({ start_date: '2026-10-01T19:30:00', end_date: '2027-06-01T20:00:00' });
    expect(patch.headers['If-Match']).toBe('"3"');
    expect(await screen.findByText('“Evening walk” is now at 19:30.')).toBeInTheDocument();
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_accepted', { use_case: 'reschedule', edited: false });
    expect(screen.queryByText(/around 19:30, not 07:00/)).not.toBeInTheDocument();
  });

  test('"Not now" hides a draft for 4 weeks; Undo brings it back', async () => {
    fetch.mockReturnValueOnce(jsonResponse(DRAFTS)).mockReturnValue(jsonResponse({}));
    renderCoach();
    userEvent.click(await screen.findByRole('button', { name: 'Not now: Long run' }));
    expect(screen.queryByText(/Thursday goes best/)).not.toBeInTheDocument();
    await waitFor(() => expect(call(1).method).toBe('PUT'));
    expect(call(1).url).toBe('http://api.test/api/v1/users/u1/ai/drafts/reschedule/a2/dismiss');
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_dismissed', { use_case: 'reschedule' });
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    expect(await screen.findByText(/Thursday goes best/)).toBeInTheDocument();
    expect(call(2).method).toBe('DELETE');
  });

  test('a failed move puts the draft back', async () => {
    fetch.mockReturnValueOnce(jsonResponse(DRAFTS))
      .mockReturnValueOnce(jsonResponse({ message: 'Changed elsewhere', code: 'PRECONDITION_FAILED' }, { ok: false, status: 412 }));
    renderCoach();
    userEvent.click(await screen.findByRole('button', { name: 'Move “Evening walk” to 19:30' }));
    expect(await screen.findByText(/around 19:30, not 07:00/)).toBeInTheDocument();
  });

  test('nothing without opt-in, plan feature or flag, and nothing without drafts', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: ON });
    const a = renderCoach();
    expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
    a.unmount();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true },
      entitlements: { ...ON, features: { ...ON.features, 'ai.coaching': false } } });
    const b = renderCoach();
    expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
    b.unmount();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: { ...ON, flags: { ...ON.flags, ai_coaching: false } } });
    const c = renderCoach();
    expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
    c.unmount();
    expect(fetch).not.toHaveBeenCalled();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: ON });
    fetch.mockReturnValue(jsonResponse({ ...DRAFTS, output: { items: [] } }));
    renderCoach();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
  });
});
