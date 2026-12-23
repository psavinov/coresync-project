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
const WALK = { version: 3, start_date: '2026-10-01T07:00:00', end_date: '2027-06-01T07:30:00', duration_minutes: 30, repeat: true,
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

const RISK = {
  use_case: 'slip_risk', kind: 'draft', label: 'ai_suggestion',
  output: { items: [{ action_id: 'a3', chance_pct: 22, remedy: 'pause', to_time: null,
    text: '“Read 20 pages” is due tomorrow and may slip: done 2 of the last 9 times. Pausing it for now would take your score from 61 to 66.' }] },
  actions: { a3: { ...WALK, summary: 'Read 20 pages', goal_id: 'g3' } },
};
const EMPTY = (useCase) => ({ use_case: useCase, kind: 'draft', output: { items: [] }, actions: {} });

/** fetch by URL: GETs answer `get[path]` (default: no drafts), other methods `write` (default {}). */
function serve({ risk = EMPTY('slip_risk'), reflection = EMPTY('reflection_prompt'), reschedule = EMPTY('reschedule'), write } = {}) {
  fetch.mockImplementation((url, init = {}) => {
    if ((init.method || 'GET') !== 'GET') return write ? write(url, init) : jsonResponse({});
    if (url.endsWith('/ai/slip-risk')) return jsonResponse(risk);
    if (url.endsWith('/ai/reflection')) return jsonResponse(reflection);
    if (url.endsWith('/ai/reschedule')) return jsonResponse(reschedule);
    return jsonResponse({});
  });
}
const writes = () => fetch.mock.calls.filter(([, init]) => init?.method && init.method !== 'GET')
  .map(([url, init]) => ({ url, method: init.method, body: init.body && JSON.parse(init.body), headers: init.headers }));

const renderCoach = () => render(<MemoryRouter><TodayCoach /></MemoryRouter>, { wrapper: FeedbackProvider });

beforeEach(() => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: ON });
});

describe('movedTimes (I-16.13)', () => {
  test('keeps the days and the length, moves the time', () => {
    expect(movedTimes(WALK, '19:30')).toEqual({ start_date: '2026-10-01T19:30:00', duration_minutes: 30, end_date: '2027-06-01T00:00:00' });
    expect(movedTimes({ start_date: '2026-12-01T21:00:00', end_date: '2026-12-01T22:30:00', duration_minutes: 90 }, '23:00'))
      .toEqual({ start_date: '2026-12-01T23:00:00', duration_minutes: 90, end_date: null });
    expect(movedTimes({ repeat: true, start_date: '2026-12-01T21:00:00' }, '08:15'))
      .toEqual({ start_date: '2026-12-01T08:15:00', duration_minutes: null, end_date: null });
  });
});

describe('Coach on Today (I-16.13, I-16.14)', () => {
  test('better times: shown as an AI suggestion; "Move" patches the times with If-Match', async () => {
    serve({ reschedule: DRAFTS });
    renderCoach();
    expect(await screen.findByRole('heading', { name: 'Coach' })).toBeInTheDocument();
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(screen.getByText(/around 19:30, not 07:00/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Change the day of “Long run”' })).toHaveAttribute('href', '/app/goals/g2');
    await waitFor(() => expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'reschedule' }));
    expect(analytics.trackEvent).not.toHaveBeenCalledWith('ai_draft_shown', { use_case: 'slip_risk' });   // none

    userEvent.click(screen.getByRole('button', { name: 'Move “Evening walk” to 19:30' }));
    await waitFor(() => expect(writes()).toHaveLength(1));
    const [patch] = writes();
    expect(patch.method).toBe('PATCH');
    expect(patch.url).toBe('http://api.test/api/v1/users/u1/actions/a1');
    expect(patch.body).toEqual({ start_date: '2026-10-01T19:30:00', duration_minutes: 30, end_date: '2027-06-01T00:00:00' });
    expect(patch.headers['If-Match']).toBe('"3"');
    expect(await screen.findByText('“Evening walk” is now at 19:30.')).toBeInTheDocument();
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_accepted', { use_case: 'reschedule', edited: false });
    expect(screen.queryByText(/around 19:30, not 07:00/)).not.toBeInTheDocument();
  });

  test('at-risk actions come first with their remedy; an action at risk isn\'t repeated as a better time', async () => {
    const risky = { ...RISK, output: { items: [...RISK.output.items, { action_id: 'a1', chance_pct: 30, remedy: 'time',
      to_time: '19:30', text: '“Evening walk” is due today and may slip: done 3 of the last 10 times. Moving it to 19:30 could help.' }] },
    actions: { ...RISK.actions, a1: WALK } };
    serve({ risk: risky, reschedule: DRAFTS });
    renderCoach();
    const heading = await screen.findByRole('heading', { name: 'At risk this week' });
    expect(heading).toBeInTheDocument();
    expect(screen.getByText(/Pausing it for now would take your score from 61 to 66/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open the goal of “Read 20 pages”' })).toHaveAttribute('href', '/app/goals/g3');
    expect(screen.getAllByRole('button', { name: 'Move “Evening walk” to 19:30' })).toHaveLength(1);   // not twice
    expect(screen.queryByText(/around 19:30, not 07:00/)).not.toBeInTheDocument();
    expect(screen.getByText(/Thursday goes best/)).toBeInTheDocument();                            // other draft stays
    expect(screen.getAllByText('AI suggestion')).toHaveLength(2);
    await waitFor(() => expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'slip_risk' }));
    userEvent.click(screen.getByRole('button', { name: 'Move “Evening walk” to 19:30' }));
    await waitFor(() => expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_accepted', { use_case: 'slip_risk', edited: false }));
  });

  test('one question about what keeps getting in the way, with its remedy; its action isn\'t repeated', async () => {
    const reflection = { use_case: 'reflection_prompt', kind: 'draft', label: 'ai_suggestion',
      output: { items: [{ action_id: 'a1', theme: 'motivation', remedy: 'value', to_time: null, value_id: 'v1',
        text: '“Evening walk” hasn\'t felt worth it lately. What does it give you for Health?' }] },
      actions: { a1: WALK } };
    serve({ reflection, reschedule: DRAFTS });
    renderCoach();
    expect(await screen.findByRole('heading', { name: 'One question' })).toBeInTheDocument();
    expect(screen.getByText(/What does it give you for Health\?/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open the value of “Evening walk”' })).toHaveAttribute('href', '/app/values/v1');
    expect(screen.queryByText(/around 19:30, not 07:00/)).not.toBeInTheDocument();          // a1 is asked about
    expect(screen.getByText(/Thursday goes best/)).toBeInTheDocument();
    await waitFor(() => expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'reflection_prompt' }));
  });

  test('a forgotten action links to its goal to set a reminder', async () => {
    const reflection = { use_case: 'reflection_prompt', kind: 'draft', label: 'ai_suggestion',
      output: { items: [{ action_id: 'a1', theme: 'forgot', remedy: 'reminder', to_time: null, value_id: null,
        text: '“Evening walk” keeps slipping your mind. Would a reminder help?' }] },
      actions: { a1: WALK } };
    serve({ reflection });
    renderCoach();
    expect(await screen.findByRole('link', { name: 'Set a reminder for “Evening walk”' })).toHaveAttribute('href', '/app/goals/g1');
  });

  test('"Not now" hides a draft for 4 weeks; Undo brings it back', async () => {
    serve({ risk: RISK });
    renderCoach();
    userEvent.click(await screen.findByRole('button', { name: 'Not now: Read 20 pages' }));
    expect(screen.queryByText(/Pausing it/)).not.toBeInTheDocument();
    await waitFor(() => expect(writes()).toHaveLength(1));
    expect(writes()[0]).toMatchObject({ method: 'PUT', url: 'http://api.test/api/v1/users/u1/ai/drafts/slip_risk/a3/dismiss' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_dismissed', { use_case: 'slip_risk' });
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    expect(await screen.findByText(/Pausing it/)).toBeInTheDocument();
    expect(writes()[1].method).toBe('DELETE');
  });

  test('a failed move puts the draft back', async () => {
    serve({ reschedule: DRAFTS, write: () => jsonResponse({ message: 'Changed elsewhere', code: 'PRECONDITION_FAILED' }, { ok: false, status: 412 }) });
    renderCoach();
    userEvent.click(await screen.findByRole('button', { name: 'Move “Evening walk” to 19:30' }));
    expect(await screen.findByText(/around 19:30, not 07:00/)).toBeInTheDocument();
  });

  test('nothing without opt-in, plan feature or flag, and nothing without drafts', async () => {
    serve({ reschedule: DRAFTS, risk: RISK });
    for (const auth of [
      { profile: PROFILE, entitlements: ON },
      { profile: { ...PROFILE, ai_opt_in: true }, entitlements: { ...ON, features: { ...ON.features, 'ai.coaching': false } } },
      { profile: { ...PROFILE, ai_opt_in: true }, entitlements: { ...ON, flags: { ...ON.flags, ai_coaching: false } } },
    ]) {
      useAuth.mockReturnValue(auth);
      const view = renderCoach();
      expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
      view.unmount();
    }
    expect(fetch).not.toHaveBeenCalled();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: ON });
    serve();
    renderCoach();
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
    expect(screen.queryByRole('heading', { name: 'Coach' })).not.toBeInTheDocument();
  });
});
