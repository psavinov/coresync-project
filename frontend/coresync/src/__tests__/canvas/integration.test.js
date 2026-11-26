/**
 * Integration tests: real providers (Auth, Canvas, Scroll) with fetch() mocked
 * at the network boundary.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { ACTION, GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test';
// Value titles also appear in the shell's values sidebar (I-04.02): match the canvas card only.
const CARD = { selector: '.canvas-node-title' };
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

function routeFetch(overrides = {}) {
  const routes = {
    [`${API}/users/u1/values`]: VALUES,
    [`${API}/users/u1/goals`]: [GOAL],
    [`${API}/users/u1/actions`]: [ACTION],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/default_values`]: [{ _id: 'd1', title: 'Family', description: 'Family bond' }],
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
  expect(screen.getByRole('heading', { name: 'What it is all about' })).toBeInTheDocument();
  expect(screen.queryByText('Add ▾')).toBeNull();
});

test('logged-in user opens the canvas and sees values loaded from the API', async () => {
  login();
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText('Health', CARD)).toBeInTheDocument();
  expect(screen.getByText('Family', CARD)).toBeInTheDocument();
  expect(screen.queryByText('Welcome to CoreSync')).toBeNull();
  const urls = fetch.mock.calls.map((c) => c[0]);
  expect(urls).toEqual(expect.arrayContaining([`${API}/users/u1/values`, `${API}/users/u1/goals`, `${API}/users/u1/actions`, `${API}/default_values`, `${API}/users/u1/actions/due-today`]));
});

test('values are ordered by weight', async () => {
  login();
  const { container } = render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  await screen.findByText('Health', CARD);
  const titles = [...container.querySelectorAll('.canvas-value-node .canvas-node-title')].map((n) => n.textContent);
  expect(titles).toEqual(['Family', 'Health']);
});

test('drilling into a value shows its goals', async () => {
  login();
  const { container } = render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  await screen.findByText('Health', CARD);
  userEvent.click(container.querySelectorAll('.open-goals-handler.cs-icon-arrow-out')[0]);
  expect(await screen.findByText('Weekly dinner')).toBeInTheDocument();
  expect(screen.getByText('Hide achieved goals')).toBeInTheDocument();
  userEvent.click(within(container.querySelector('.toolbar-breadcrumb')).getByText('Values'));
  // "Values" goes to /app/values, the grid (I-04.07)
  expect(await screen.findByRole('heading', { level: 2, name: 'Health' })).toBeInTheDocument();
});

test('logging out returns to the landing page', async () => {
  login();
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  await screen.findByText('Health', CARD);
  userEvent.click(screen.getByText(PROFILE.name));
  userEvent.click(screen.getByText('Log out'));
  await waitFor(() => expect(screen.getByText('Get started')).toBeInTheDocument());
  expect(localStorage.getItem('coreSyncHasSession')).toBeNull();
  expect(fetch.mock.calls.map((c) => c[0])).toContain(`${API}/auth/logout`);
  expect(JSON.stringify({ ...sessionStorage, ...localStorage })).not.toContain(PROFILE.token);
});

test('empty account shows the "create one" hint', async () => {
  login();
  routeFetch({ [`${API}/users/u1/values`]: [], [`${API}/users/u1/goals`]: [], [`${API}/users/u1/actions`]: [] });
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText(/You have no values yet/)).toBeInTheDocument();
});

test('[FE-05] clicking a value card highlights it', async () => {
  login();
  const { container } = render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  await screen.findByText('Health', CARD);
  userEvent.click(container.querySelectorAll('.canvas-value-node')[1]);
  expect(container.querySelectorAll('.canvas-value-node')[1]).toHaveClass('selected-value');
});

test('[FE-07] a failed values request is surfaced to the user', async () => {
  login();
  routeFetch({ [`${API}/users/u1/values`]: undefined });
  fetch.mockImplementation((url) => (url.endsWith('/values')
    ? Promise.resolve({ ok: false, status: 500, json: () => Promise.reject(new SyntaxError('<html>')) })
    : jsonResponse(url.endsWith('/auth/refresh') ? PROFILE : [])));
  render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  expect(await screen.findByText('Request failed (HTTP 500).')).toBeInTheDocument();
});

test('deleting a value archives it; Undo restores it with its goals (I-04.06)', async () => {
  login();
  let archived = false;
  routeFetch();
  const base = fetch.getMockImplementation();
  fetch.mockImplementation((url, init) => {
    if (url === `${API}/users/u1/values/v1/archive`) { archived = true; return jsonResponse({ ...VALUE, archived_at: '2026-11-26T10:00:00' }); }
    if (url === `${API}/users/u1/values/v1/restore`) { archived = false; return jsonResponse(VALUE); }
    if (url === `${API}/users/u1/values`) return jsonResponse(archived ? VALUES.slice(1) : VALUES);
    if (url === `${API}/users/u1/goals`) return jsonResponse(archived ? [] : [GOAL]);
    return base(url, init);
  });
  const { container } = render(<App />);
  userEvent.click(await screen.findByText('Keep improving'));
  await screen.findByText('Family', CARD);
  const card = [...container.querySelectorAll('.canvas-value-node')].find((n) => n.textContent.includes('Family'));
  userEvent.click(card.querySelector('.cs-icon-trash'));
  expect(await screen.findByText("Deleted 'Family' and its goals.")).toBeInTheDocument();
  await waitFor(() => expect(screen.queryByText('Family', CARD)).toBeNull());
  expect(fetch.mock.calls.some(([url, init]) => url.endsWith('/values/v1/archive') && init.method === 'POST')).toBe(true);
  userEvent.click(screen.getByRole('button', { name: 'Undo' }));
  expect(await screen.findByText('Family', CARD)).toBeInTheDocument();
  expect(await screen.findByText('Restored.')).toBeInTheDocument();
});
