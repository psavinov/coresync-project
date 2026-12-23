import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { addDays, subDays } from 'date-fns';
import TodayView, { dueSoonGoals, insightsAllowed, streakDays } from '../../canvas/TodayView';
import { catchUpItems } from '../../canvas/CatchUp';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { ACTION, GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import { formatIsoDay } from '../../util/dates';
import { clearCheckInQueue } from '../../util/offlineQueue';
import { HintsProvider } from '../../hints/HintsProvider';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
let liveListener = () => {};
vi.mock('../../context/NotificationsContext', () => ({
  useNotifications: () => ({ subscribe: (fn) => { liveListener = fn; return () => {}; } }),
}));

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
const NOW = new Date();
const iso = (date) => formatIsoDay(date);
const HEALTH = { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00aa00' };
const DUE = [ACTION, { ...ACTION, _id: 'a2', summary: 'Run 5k', value_id: 'v2', goal_id: 'g2' }];

function routes(overrides = {}) {
  const table = {
    [`${API}/users/u1/actions/due-today`]: DUE,
    [`${API}/users/u1/report`]: { insights: { top: [{ code: 'GOALS_OVERDUE', entity_ids: ['g1'], params: { count: 1 } }] } },
    ...overrides,
  };
  fetch.mockImplementation((url, init) => {
    if (url.startsWith(`${API}/users/u1/action-logs`)) return jsonResponse(table.logs || []);
    if (url.endsWith('/logs') && init?.method === 'POST') return table.checkIn || jsonResponse({});
    return url in table ? jsonResponse(table[url]) : jsonResponse({}, { ok: false, status: 404 });
  });
}

function renderToday(props = {}) {
  const all = { values: [VALUE, HEALTH], goals: [GOAL], onAddValue: vi.fn(), ...props };
  const utils = render(<MemoryRouter><FeedbackProvider><TodayView {...all} /></FeedbackProvider></MemoryRouter>);
  return { ...utils, props: all };
}

beforeEach(async () => {
  useAuth.mockReturnValue({ profile: PROFILE });
  await clearCheckInQueue();
});

describe('Catch up (I-04.29)', () => {
  const YESTERDAY = iso(subDays(NOW, 1));
  const item = (extra) => ({ action_id: 'm1', goal_id: 'g1', value_id: 'v1', summary: 'Stretch', date: YESTERDAY, repeat: true,
    start_date: '2024-05-01T07:00:00', duration_minutes: null, ...extra });
  const missed = (list) => ({ [`${API}/users/u1/missed-occurrences?days=7`]: list });
  const posts = (path) => fetch.mock.calls.filter(([url, init]) => url.endsWith(path) && init?.method === 'POST');

  test('yesterday\u2019s repeats and one-offs of the last week, latest first', () => {
    const old = iso(subDays(NOW, 4));
    expect(catchUpItems([item({ action_id: 'r-old', date: old }), item({ action_id: 'once', date: old, repeat: false }), item()])
      .map((i) => i.action_id)).toEqual(['m1', 'once']);
  });

  test('Done records yesterday, the streak counts it and today\u2019s list stays', async () => {
    routes(missed([item({ action_id: 'a1', summary: 'Call mom' })]));
    const { container } = renderToday();
    const section = (await screen.findByRole('heading', { name: 'Catch up' })).closest('section');
    expect(within(section).getByText('Yesterday \u00b7 Weekly dinner')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
    userEvent.click(within(section).getByRole('button', { name: /^Mark Call mom done on/ }));
    expect(await screen.findByText('Done: Call mom')).toBeInTheDocument();
    expect(JSON.parse(posts('/actions/a1/logs')[0][1].body)).toEqual({ date: YESTERDAY, status: 'done' });
    expect(screen.queryByRole('heading', { name: 'Catch up' })).not.toBeInTheDocument();
    expect(screen.getByText('1-day streak')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Mark Call mom done' })).toBeInTheDocument();
    expect(screen.getByText('0 of 2 done today')).toBeInTheDocument();
  });

  test('Skip asks for a reason for that day; a failure puts it back', async () => {
    routes(missed([item()]));
    renderToday();
    userEvent.click(await screen.findByRole('button', { name: /^Skip Stretch on/ }));
    userEvent.click(await screen.findByRole('button', { name: 'Forgot' }));
    await waitFor(() => expect(posts('/actions/m1/logs')).toHaveLength(2));
    expect(JSON.parse(posts('/actions/m1/logs')[1][1].body)).toEqual({ date: YESTERDAY, status: 'skipped', reason: 'forgot' });
  });

  test('a failed check-in puts the item back', async () => {
    routes({ ...missed([item()]), checkIn: jsonResponse({ code: 'SERVER_ERROR', message: 'x' }, { ok: false, status: 500 }) });
    renderToday();
    userEvent.click(await screen.findByRole('button', { name: /^Mark Stretch done on/ }));
    expect(await screen.findByRole('button', { name: /^Mark Stretch done on/ })).toBeInTheDocument();
  });

  test('a one-off moves to today or tomorrow at its time; repeats can\u2019t move', async () => {
    routes(missed([item(), item({ action_id: 'm2', summary: 'Buy shoes', repeat: false, start_date: '2024-05-09T10:30:00', duration_minutes: 45 })]));
    const updateAction = vi.fn((u, id, data, token, ok) => ok({}));
    renderToday({ updateAction });
    userEvent.click(await screen.findByRole('button', { name: 'Move to today: Buy shoes' }));
    expect(updateAction).toHaveBeenCalledWith('u1', 'm2', { start_date: `${iso(NOW)}T10:30:00`, end_date: null, duration_minutes: 45 },
      PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText('“Buy shoes” is now due today.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Move to .*: Stretch/ })).not.toBeInTheDocument();
    updateAction.mockImplementation((u, id, data, token, ok, fail) => fail({ status: 500 }));
    userEvent.click(screen.getByRole('button', { name: 'Move to tomorrow: Buy shoes' }));
    expect(updateAction.mock.calls[1][2].start_date).toBe(`${iso(addDays(NOW, 1))}T10:30:00`);
    expect(await screen.findByText(/couldn't move the action/)).toBeInTheDocument();
  });
});

describe('TodayView (I-04.15)', () => {
  test('due actions grouped by value with progress, streak and the top insight', async () => {
    routes({ logs: [{ action_id: 'x', occurrence_date: iso(subDays(NOW, 1)), status: 'done' },
      { action_id: 'x', occurrence_date: iso(subDays(NOW, 2)), status: 'done' }] });
    renderToday();
    expect(await screen.findByRole('heading', { level: 3, name: 'Family' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 3, name: 'Health' })).toBeInTheDocument();
    expect(screen.getByText('09:00 · Weekly dinner')).toBeInTheDocument();  // B-069: its time, then its goal
    expect(await screen.findByText('2-day streak')).toBeInTheDocument();
    expect(screen.getByText('0 of 2 done today')).toBeInTheDocument();
    expect(await screen.findByText('1 goal is past its deadline.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open report' })).toHaveAttribute('href', '/app/report');
  });

  test('I-16.15: after Skip an optional "What got in the way?"; a chip re-sends the skip with its reason', async () => {
    routes();
    renderToday();
    userEvent.click(await screen.findByRole('button', { name: 'Skip Run 5k today' }));
    const prompt = await screen.findByRole('heading', { name: 'What got in the way of “Run 5k”?' });
    expect(prompt).toBeInTheDocument();
    expect(fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a2/logs'))).toHaveLength(1);   // skip is saved
    userEvent.click(screen.getByRole('button', { name: 'Low energy' }));
    await waitFor(() => expect(fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a2/logs'))).toHaveLength(2));
    const [, second] = fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a2/logs'));
    expect(JSON.parse(second[1].body)).toEqual({ date: iso(NOW), status: 'skipped', reason: 'energy' });
    expect(await screen.findByText('Thanks, noted.')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: /What got in the way/ })).not.toBeInTheDocument();
  });

  test('I-16.15: "Not now" closes it with nothing sent; "Other…" sends a note; a crisis note shows the resources card', async () => {
    routes();
    renderToday();
    userEvent.click(await screen.findByRole('button', { name: 'Skip Run 5k today' }));
    userEvent.click(await screen.findByRole('button', { name: 'Close without a reason' }));
    expect(screen.queryByRole('heading', { name: /What got in the way/ })).not.toBeInTheDocument();
    expect(fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a2/logs'))).toHaveLength(1);

    routes({ checkIn: jsonResponse({ status: 'skipped', support: { category: 'self_harm', message: 'You are not alone.',
      resources: [{ name: 'Helpline', contact: '024' }] } }) });
    userEvent.click(await screen.findByRole('button', { name: 'Skip Call mom today' }));
    userEvent.click(await screen.findByRole('button', { name: 'Other…' }));
    const note = screen.getByLabelText('In a few words (optional)');
    expect(note).toHaveFocus();
    userEvent.type(note, 'Too much going on');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('You are not alone.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '024' })).toHaveAttribute('href', 'tel:024');
    const last = fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a1/logs')).pop();
    expect(JSON.parse(last[1].body)).toEqual({ date: iso(NOW), status: 'skipped', note: 'Too much going on' });
    userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByText('You are not alone.')).not.toBeInTheDocument();
  });

  test('swipe right is Done, swipe left is Skip; a failure puts the action back', async () => {
    routes({ checkIn: jsonResponse({ code: 'NOT_AN_OCCURRENCE', message: 'x' }, { ok: false, status: 400 }) });
    renderToday();
    const run = (await screen.findByText('Run 5k')).closest('li');
    fireEvent.touchStart(run, { touches: [{ clientX: 200 }] });
    fireEvent.touchEnd(run, { changedTouches: [{ clientX: 50 }] });
    const call = fetch.mock.calls.find(([url]) => url.endsWith('/actions/a2/logs'));
    expect(JSON.parse(call[1].body).status).toBe('skipped');
    expect(await screen.findByText('Run 5k')).toBeInTheDocument();        // rolled back after the error
    const mom = screen.getByText('Call mom').closest('li');
    fireEvent.touchStart(mom, { touches: [{ clientX: 10 }] });
    fireEvent.touchEnd(mom, { changedTouches: [{ clientX: 30 }] });         // too short: nothing happens
    expect(fetch.mock.calls.filter(([url]) => url.endsWith('/actions/a1/logs'))).toHaveLength(0);
    fireEvent.touchStart(mom, { touches: [{ clientX: 10 }] });
    fireEvent.touchEnd(mom, { changedTouches: [{ clientX: 200 }] });
    const done = fetch.mock.calls.find(([url]) => url.endsWith('/actions/a1/logs'));
    expect(JSON.parse(done[1].body).status).toBe('done');
  });

  test('[B-066 → DS-20] the swipe explanation is a tip on touch screens only (after the 2 s delay); items keep their names', async () => {
    const original = window.matchMedia;
    const pointer = (coarse) => { window.matchMedia = vi.fn((q) => ({ matches: coarse && q === '(pointer: coarse)', media: q,
      addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })); };
    const withHints = () => render(<MemoryRouter><HintsProvider><FeedbackProvider>
      <TodayView values={[VALUE, HEALTH]} goals={[GOAL]} onAddValue={vi.fn()} />
    </FeedbackProvider></HintsProvider></MemoryRouter>);
    try {
      localStorage.clear(); sessionStorage.clear();
      routes({ [`${API}/users/u1/report`]: { insights: { top: [] } } });   // no insight banner: tips wait for banners
      pointer(true);
      const { unmount } = withHints();
      const tip = await screen.findByRole('note', { name: 'Swipe to check in.' }, { timeout: 4000 });
      expect(tip).toHaveTextContent('Right for Done, left for Skip.');
      screen.getAllByRole('listitem').forEach((li) => expect(li).not.toHaveAttribute('title'));
      unmount();
      sessionStorage.clear();
      pointer(false);
      withHints();
      await screen.findByText('Run 5k');
      await new Promise((resolve) => { setTimeout(resolve, 2600); });
      expect(screen.queryByRole('note')).toBeNull();
    } finally {
      window.matchMedia = original;
    }
  }, 10000);

  test('nothing due suggests planning for the most important value; no values suggests adding one', async () => {
    routes({ [`${API}/users/u1/actions/due-today`]: [], [`${API}/users/u1/report`]: { insights: { top: [] } } });
    const { unmount } = renderToday();
    expect(await screen.findByText('Nothing is due today.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Plan an action for Family' })).toHaveAttribute('href', '/app/values/v1');
    unmount();
    const { props } = renderToday({ values: [], goals: [] });
    userEvent.click(await screen.findByRole('button', { name: 'Add a value' }));
    expect(props.onAddValue).toHaveBeenCalled();
  });

  test('goals due in the next 14 days', async () => {
    routes();
    renderToday({ goals: [{ ...GOAL, deadline: iso(addDays(NOW, 3)) }, { ...GOAL, _id: 'g9', title: 'Far', deadline: iso(addDays(NOW, 40)) }] });
    expect(await screen.findByRole('heading', { name: 'Due in the next 14 days' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Weekly dinner' })).toHaveAttribute('href', '/app/goals/g1');
    expect(screen.queryByRole('link', { name: 'Far' })).toBeNull();
  });

  test('offline, check-ins are saved on the device and sent with their key when back online (I-15.12)', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, token: null, offline: true } });
    routes();
    const view = renderToday();
    userEvent.click((await screen.findAllByRole('button', { name: 'Mark Call mom done' }))[0]);
    expect(await screen.findByText('1 check-in saved on this device')).toBeInTheDocument();
    expect(screen.queryByText('Call mom')).toBeNull();                       // counted as done meanwhile
    expect(screen.getByText('1 of 2 done today')).toBeInTheDocument();
    expect(fetch.mock.calls.filter(([url, init]) => url.endsWith('/logs') && init?.method === 'POST')).toHaveLength(0);

    useAuth.mockReturnValue({ profile: PROFILE });                            // signed in again, online
    // TodayView is memoised; the real AuthContext re-renders it, the mocked hook needs new props.
    view.rerender(<MemoryRouter><FeedbackProvider><TodayView {...view.props} values={[...view.props.values]} /></FeedbackProvider></MemoryRouter>);
    expect(await screen.findByText('1 offline check-in synced.')).toBeInTheDocument();
    const posts = fetch.mock.calls.filter(([url, init]) => url.endsWith('/actions/a1/logs') && init?.method === 'POST');
    expect(posts).toHaveLength(1);
    expect(JSON.parse(posts[0][1].body)).toMatchObject({ status: 'done', date: iso(NOW) });
    expect(posts[0][1].headers['Idempotency-Key']).toBeTruthy();
    await waitFor(() => expect(screen.queryByText(/saved on this device/)).toBeNull());
  });

  test('a check-in whose connection drops is queued instead of lost (I-15.12)', async () => {
    const dropped = Promise.reject(new TypeError('Failed to fetch'));
    dropped.catch(() => {});   // rejected before the click asks for it: not an unhandled rejection
    routes({ checkIn: dropped });
    renderToday();
    userEvent.click((await screen.findAllByRole('button', { name: 'Mark Run 5k done' }))[0]);
    expect(await screen.findByText(/Saved on this device: Run 5k/, {}, { timeout: 3000 })).toBeInTheDocument();
    expect(screen.queryByText("We couldn't save that check-in. Please try again.")).toBeNull();
  });

  test('helpers', () => {
    const day = (n) => ({ action_id: 'a', occurrence_date: iso(subDays(NOW, n)), status: 'done' });
    expect(streakDays([day(0), day(1), day(2), day(4)])).toBe(3);
    expect(streakDays([day(1), day(2)])).toBe(2);
    expect(streakDays([day(2)])).toBe(0);
    expect(streakDays([{ ...day(0), status: 'skipped' }])).toBe(0);
    const goals = [{ _id: 'b', deadline: iso(addDays(NOW, 5)) }, { _id: 'a', deadline: iso(NOW) },
      { _id: 'c', deadline: iso(subDays(NOW, 1)) }, { _id: 'd', deadline: iso(addDays(NOW, 2)), achieved: true }, { _id: 'e' }];
    expect(dueSoonGoals(goals).map((g) => g._id)).toEqual(['a', 'b']);
  });

  test('no axe violations', async () => {
    routes();
    const { container } = renderToday();
    await screen.findByText('Run 5k');
    await waitFor(() => expect(fetch.mock.calls.length).toBeGreaterThan(2));
    expect(await axeViolations(container)).toEqual([]);
  });
});

test('the top insight can be hidden for 30 days and restored (I-02.16)', async () => {
  routes({ logs: [{ action_id: 'x', occurrence_date: iso(subDays(NOW, 1)), status: 'done' }] });   // DS-23: after a check-in
  const base = fetch.getMockImplementation();
  fetch.mockImplementation((url, init) => {
    if (url.includes('/insights/')) return jsonResponse({ code: 'GOALS_OVERDUE', entity_id: '_' });
    return base(url, init);
  });
  renderToday();
  userEvent.click(await screen.findByRole('button', { name: 'Hide' }));
  expect(screen.queryByText('1 goal is past its deadline.')).toBeNull();
  const put = fetch.mock.calls.find(([url]) => url.endsWith('/insights/GOALS_OVERDUE/_/dismiss'));
  expect(put[1].method).toBe('PUT');
  userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
  expect(await screen.findByText('1 goal is past its deadline.')).toBeInTheDocument();
  expect(fetch.mock.calls.some(([url, init]) => url.endsWith('/dismiss') && init.method === 'DELETE')).toBe(true);
});

test('a reminder arriving now shows up without a reload (I-08.17)', async () => {
  routes({ [`${API}/users/u1/actions/due-today`]: [] });
  renderToday();
  expect(await screen.findByText('Nothing is due today.')).toBeInTheDocument();
  routes({ [`${API}/users/u1/actions/due-today`]: [ACTION] });
  act(() => { liveListener({ event: 'notification.created', data: { type: 'reminder.due', id: '01R' } }); });
  expect(await screen.findByText('Call mom')).toBeInTheDocument();
  act(() => { liveListener({ event: 'notification.created', data: { type: 'report.ready', id: '01S' } }); });
  expect(fetch.mock.calls.filter(([url]) => url.endsWith('/actions/due-today'))).toHaveLength(2);
});

test('DS-23 (F9): no insight before the first check-in or in the first 7 days after onboarding', () => {
  const now = new Date(2024, 4, 10);
  const log = [{ status: 'done' }];
  expect(insightsAllowed({}, [], now)).toBe(false);
  expect(insightsAllowed({}, log, now)).toBe(true);
  expect(insightsAllowed({ onboarding: { finished_at: '2024-05-06T10:00:00' } }, log, now)).toBe(false);
  expect(insightsAllowed({ onboarding: { finished_at: '2024-05-03T10:00:00' } }, log, now)).toBe(true);
});
