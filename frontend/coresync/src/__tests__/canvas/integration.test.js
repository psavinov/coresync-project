/**
 * Integration tests: real providers (Auth, Canvas, Scroll) with fetch() mocked
 * at the network boundary.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { ACTION, GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
// Value titles also appear in the shell's values sidebar (I-04.02): match the values grid card only (I-04.07).
const CARD = { selector: 'li h2 a' };
/** "Keep improving" lands on Today (I-04.15); the values grid is one tab away. */
async function openGrid() {
  userEvent.click(await screen.findByText('Keep improving'));
  userEvent.click((await screen.findAllByRole('link', { name: 'Values' }))[0]);
  await screen.findByText('Health', CARD);
}

const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

function routeFetch(overrides = {}) {
  const routes = {
    [`${API}/users/u1/values?all=true`]: VALUES,
    [`${API}/users/u1/goals?all=true`]: [GOAL],
    [`${API}/users/u1/actions?all=true`]: [ACTION],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/auth/refresh`]: PROFILE,
    [`${API}/auth/logout`]: { message: 'Logged out.' },
    ...overrides,
  };
  fetch.mockImplementation((url) => {
    if (url in routes) return jsonResponse(routes[url]);
    return jsonResponse({ error: 'Not Found', message: url }, { ok: false, status: 404 });
  });
}

/** A returning user: only the non-secret hint is stored; the session comes back via the refresh cookie. */
function login() {
  localStorage.setItem('coreSyncHasSession', '1');
}

beforeEach(() => routeFetch());

test('a returning visitor is restored from the refresh cookie, nothing secret is stored', async () => {
  login();
  render(<App />);
  expect(await screen.findByText('Keep improving')).toBeInTheDocument();
  const refreshCall = fetch.mock.calls.find((c) => c[0] === `${API}/auth/refresh`);
  expect(refreshCall[1]).toMatchObject({ method: 'POST', credentials: 'include' });
  expect(refreshCall[1].headers['X-CoreSync-Client']).toBe('web');
  expect(JSON.stringify({ ...sessionStorage, ...localStorage })).not.toContain(PROFILE.token);
});

test('anonymous visitor sees the landing page', () => {
  render(<App />);
  expect(screen.getByText('Welcome to CoreSync')).toBeInTheDocument();
  expect(screen.getByText('Get started')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Live by what matters most' })).toBeInTheDocument();
  expect(screen.queryByText('Add ▾')).toBeNull();
});

test('logged-in user opens the canvas and sees values loaded from the API', async () => {
  login();
  render(<App />);
  await openGrid();
  expect(screen.getByText('Family', CARD)).toBeInTheDocument();
  expect(screen.queryByText('Welcome to CoreSync')).toBeNull();
  const urls = fetch.mock.calls.map((c) => c[0]);
  expect(urls).toEqual(expect.arrayContaining([`${API}/users/u1/values?all=true`, `${API}/users/u1/goals?all=true`, `${API}/users/u1/actions?all=true`]));
});

test('values are ordered by weight', async () => {
  login();
  const { container } = render(<App />);
  await openGrid();
  const titles = [...container.querySelectorAll('li h2 a')].map((n) => n.textContent);
  expect(titles).toEqual(['Family', 'Health']);
});

test('drilling into a value shows its goals', async () => {
  login();
  render(<App />);
  await openGrid();
  userEvent.click(screen.getByText('Family', CARD));
  const tree = await screen.findByRole('region', { name: /^Goals for/ });         // the goal is also in the sidebar (B-005)
  expect(within(tree).getByText('Weekly dinner')).toBeInTheDocument();
  expect(screen.getByText('Hide achieved goals')).toBeInTheDocument();
  userEvent.click(screen.getAllByRole('link', { name: 'Values' })[0]);
  expect(await screen.findByText('Health', CARD)).toBeInTheDocument();
});

test('logging out returns to the landing page', async () => {
  login();
  render(<App />);
  await openGrid();
  userEvent.click(screen.getByText(PROFILE.name));
  userEvent.click(screen.getByText('Log out'));
  await waitFor(() => expect(screen.getByText('Get started')).toBeInTheDocument());
  expect(localStorage.getItem('coreSyncHasSession')).toBeNull();
  expect(fetch.mock.calls.map((c) => c[0])).toContain(`${API}/auth/logout`);
  expect(JSON.stringify({ ...sessionStorage, ...localStorage })).not.toContain(PROFILE.token);
});

test('empty account shows the "create one" hint', async () => {
  login();
  routeFetch({ [`${API}/users/u1/values?all=true`]: [], [`${API}/users/u1/goals?all=true`]: [], [`${API}/users/u1/actions?all=true`]: [] });
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText('Start by adding the values that matter to you.')).toBeInTheDocument();
});

test('Today: Done checks an action in and updates the count without a reload (I-04.15)', async () => {
  login();
  const today = new Date();
  const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  routeFetch({ [`${API}/users/u1/actions/due-today`]: [ACTION, { ...ACTION, _id: 'a2', summary: 'Plan trip' }] });
  const base = fetch.getMockImplementation();
  fetch.mockImplementation((url, init) => {
    if (url.startsWith(`${API}/users/u1/action-logs`)) return jsonResponse([]);
    if (url === `${API}/users/u1/actions/a1/logs`) return jsonResponse({ action_id: 'a1', occurrence_date: iso, status: 'done' });
    return base(url, init);
  });
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText('0 of 2 done today')).toBeInTheDocument();
  userEvent.click(screen.getByRole('button', { name: 'Mark Call mom done' }));
  expect(await screen.findByText('1 of 2 done today')).toBeInTheDocument();
  expect(screen.getByText('1-day streak')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Mark Call mom done' })).toBeNull();
  const call = fetch.mock.calls.find(([url]) => url === `${API}/users/u1/actions/a1/logs`);
  expect(JSON.parse(call[1].body)).toEqual({ date: iso, status: 'done' });
});

test('[FE-07] a failed values request is surfaced to the user', async () => {
  login();
  routeFetch({ [`${API}/users/u1/values?all=true`]: undefined });
  fetch.mockImplementation((url) => (url.endsWith('/values?all=true')
    ? Promise.resolve({ ok: false, status: 500, json: () => Promise.reject(new SyntaxError('<html>')) })
    : jsonResponse(url.endsWith('/auth/refresh') ? PROFILE : [])));
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText('Something went wrong (error 500). Please try again.')).toBeInTheDocument();
});

test('deleting a value archives it; Undo restores it with its goals (I-04.06)', async () => {
  login();
  let archived = false;
  routeFetch();
  const base = fetch.getMockImplementation();
  fetch.mockImplementation((url, init) => {
    if (url === `${API}/users/u1/values/v1/archive`) { archived = true; return jsonResponse({ ...VALUE, archived_at: '2026-11-26T10:00:00' }); }
    if (url === `${API}/users/u1/values/v1/restore`) { archived = false; return jsonResponse(VALUE); }
    if (url === `${API}/users/u1/values?all=true`) return jsonResponse(archived ? VALUES.slice(1) : VALUES);
    if (url === `${API}/users/u1/goals?all=true`) return jsonResponse(archived ? [] : [GOAL]);
    return base(url, init);
  });
  const { container } = render(<App />);
  await openGrid();
  userEvent.click(screen.getByRole('button', { name: 'Actions for Family' }));
  userEvent.click(await screen.findByRole('button', { name: 'Delete value' }));
  expect(await screen.findByText("Deleted 'Family' and its goals.")).toBeInTheDocument();
  await waitFor(() => expect(screen.queryByText('Family', CARD)).toBeNull());
  expect(fetch.mock.calls.some(([url, init]) => url.endsWith('/values/v1/archive') && init.method === 'POST')).toBe(true);
  userEvent.click(screen.getByRole('button', { name: 'Undo' }));
  expect(await screen.findByText('Family', CARD)).toBeInTheDocument();
  expect(await screen.findByText('Restored.')).toBeInTheDocument();
});
