import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
// Value titles also appear in the shell's values sidebar (I-04.02): match the canvas card only.
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values?all=true`]: VALUES,
    [`${API}/users/u1/goals?all=true`]: [GOAL],
    [`${API}/users/u1/actions?all=true`]: [],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/auth/refresh`]: PROFILE,
    [`${API}/users/u1/report`]: { metrics: { alignment: 80, follow_through: null }, insights: { problems: [], top: [], wins: [] } },
    [`${API}/users/u1/reports?limit=1`]: [],
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
});

const visit = (path) => window.history.replaceState(null, '', path);
const signedIn = () => localStorage.setItem('coreSyncHasSession', '1');

describe('routes (I-04.01)', () => {
  test('/app for an anonymous visitor redirects to the landing page and opens login', async () => {
    visit('/app/values');
    render(<App />);
    expect(await screen.findByText('Welcome to CoreSync')).toBeInTheDocument();
    expect(window.location.pathname).toBe('/');
    expect(await screen.findByText('Log in to CoreSync')).toBeInTheDocument();
  });

  test('/?login=1 from an email opens the login dialog and drops the parameter (B-015)', async () => {
    visit('/?login=1');
    render(<App />);
    expect(await screen.findByText('Log in to CoreSync')).toBeInTheDocument();
    expect(window.location.pathname + window.location.search).toBe('/');
  });

  test('DI-004: the login request is used once, so a reload after closing the dialog shows no dialog', async () => {
    visit('/?login=1');
    const { unmount } = render(<App />);
    expect(await screen.findByText('Log in to CoreSync')).toBeInTheDocument();
    await waitFor(() => expect(window.history.state?.usr?.login).toBeUndefined());
    unmount();
    render(<App />);   // the reload: same history entry
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByText('Log in to CoreSync')).not.toBeInTheDocument();
  });

  test('/?login=1 when already signed in goes to the app (B-015)', async () => {
    signedIn();
    visit('/?login=1');
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe('/app'));
    expect(window.location.search).toBe('');
    expect(screen.queryByText('Log in to CoreSync')).not.toBeInTheDocument();
  });

  test('/app restores the session first (spinner), then shows the canvas', async () => {
    signedIn();
    visit('/app');
    render(<App />);
    expect((await screen.findAllByRole('link', { name: 'Health' }))[0]).toBeInTheDocument();
    expect(window.location.pathname).toBe('/app');
  });

  test('deep link to a value opens its goals; browser back returns to the values grid', async () => {
    signedIn();
    visit('/app/values');
    window.history.pushState(null, '', '/app/values/v1');      // a real history entry to go back from
    render(<App />);
    expect((await screen.findAllByText(GOAL.title)).length).toBeGreaterThan(0);
    act(() => window.history.back());
    await waitFor(() => expect(window.location.pathname).toBe('/app/values'));
    expect((await screen.findAllByRole('link', { name: 'Health' }))[0]).toBeInTheDocument();
  });

  test('deep link to a goal opens its value with the goal', async () => {
    signedIn();
    visit('/app/goals/g1');
    render(<App />);
    expect((await screen.findAllByText(GOAL.title)).length).toBeGreaterThan(0);
  });

  test('B-091: a deleted goal or an unknown value says it is gone, with a way back', async () => {
    signedIn();
    visit('/app/goals/gone');
    const { unmount } = render(<App />);
    expect(await screen.findByText('We couldn’t find that. It may have been deleted.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Back to Values' })).toHaveAttribute('href', '/app/values');
    unmount();
    visit('/app/values/nope');
    render(<App />);
    expect(await screen.findByText('We couldn’t find that. It may have been deleted.')).toBeInTheDocument();
  });

  test('opening goals from the grid pushes /app/values/:id', async () => {
    signedIn();
    visit('/app/values');
    render(<App />);
    userEvent.click(await screen.findByText('Health', { selector: 'li h2 a' }));
    await waitFor(() => expect(window.location.pathname).toMatch(/^\/app\/values\/v\d$/));
  });

  test('/app/report deep-links to the report page; the back button leaves it (I-02.09)', async () => {
    signedIn();
    visit('/app/report');
    const { unmount } = render(<App />);
    expect(await screen.findByLabelText('80 out of 100')).toBeInTheDocument();
    unmount();
    visit('/app/values');
    render(<App />);
    userEvent.click((await screen.findAllByRole('link', { name: 'Report' }))[0]);
    expect(await screen.findByRole('heading', { name: 'Summary' })).toBeInTheDocument();
    expect(window.location.pathname).toBe('/app/report');
    act(() => window.history.back());
    await waitFor(() => expect(window.location.pathname).toBe('/app/values'));
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Summary' })).toBeNull());
  });

  test('/settings shows the settings dialog over the canvas', async () => {
    signedIn();
    visit('/settings');
    render(<App />);
    expect((await screen.findAllByRole('link', { name: 'Health' }))[0]).toBeInTheDocument();
    expect(document.querySelector('.settings-modal')).not.toBeNull();
  });

  test('B-042: Settings from the profile menu opens only Settings, even after "Add value" was used and closed', async () => {
    signedIn();
    visit('/app/values');
    render(<App />);
    expect((await screen.findAllByRole('link', { name: 'Health' }))[0]).toBeInTheDocument();
    userEvent.click(screen.getAllByRole('button', { name: 'Add value' })[0]);
    await waitFor(() => expect(document.querySelector('.value-modal')).not.toBeNull());
    userEvent.click(document.querySelector('.value-modal .btn-close'));
    await waitFor(() => expect(document.querySelector('.value-modal')).toBeNull());
    const toggles = document.querySelectorAll('header .dropdown-toggle');
    userEvent.click(toggles[toggles.length - 1]);
    userEvent.click(await screen.findByText('Settings', { selector: 'span' }));
    await waitFor(() => expect(window.location.pathname).toBe('/settings/profile'));
    expect(document.querySelector('.settings-modal')).not.toBeNull();
    expect(document.querySelector('.value-modal')).toBeNull();
  });

  test('unknown paths render the 404 page', async () => {
    visit('/nope');
    render(<App />);
    expect(await screen.findByText('Page not found')).toBeInTheDocument();
  });

  test('email links (/verify-email etc.) still land on the landing page', async () => {
    visit('/forgot-password');
    render(<App />);
    expect(await screen.findByText('Welcome to CoreSync')).toBeInTheDocument();
  });
});

describe('rollout flags (I-14.09)', () => {
  test('canvas_map / report_v2 off: their pages redirect to the old path', async () => {
    const base = fetch.getMockImplementation();
    fetch.mockImplementation((url) => (url === `${API}/me/entitlements`
      ? jsonResponse({ features: {}, roles: ['free'], flags: { canvas_map: false, report_v2: false } })
      : base(url)));
    signedIn();
    visit('/app/map');
    const { unmount } = render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe('/app/values'));
    unmount();
    visit('/app/review');
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe('/app/report'));
  });
});

describe('Community route (I-06.20)', () => {
  const withFlags = (flags, extra = {}) => {
    const base = fetch.getMockImplementation();
    fetch.mockImplementation((url) => {
      if (url === `${API}/me/entitlements`) return jsonResponse({ features: {}, roles: ['free'], flags });
      if (extra[url]) return jsonResponse(extra[url]);
      return base(url);
    });
  };

  test('social flag off (the default): /app/community goes back to Today and no nav link shows', async () => {
    withFlags({ social: false });
    signedIn();
    visit('/app/community');
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe('/app'));
    expect(screen.queryByRole('link', { name: 'Community' })).not.toBeInTheDocument();
  });

  test('social flag on: Community is in the nav and the page shows Discover', async () => {
    withFlags({ social: true }, { [`${API}/social/matches`]: { items: [], labels: {}, next_cursor: null } });
    signedIn();
    visit('/app/community');
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'People like you' })).toBeInTheDocument();
    expect((await screen.findAllByRole('link', { name: 'Community' }))[0]).toHaveAttribute('aria-current', 'page');
    expect(document.title).toMatch(/^Community/);
  });

  test('B-047: Community sits in the canvas frame, clear of the header and sidebar, and the sidebar lists the values', async () => {
    withFlags({ social: true }, { [`${API}/social/matches`]: { items: [], labels: {}, next_cursor: null } });
    signedIn();
    visit('/app/community');
    render(<App />);
    await screen.findByRole('heading', { name: 'People like you' });
    const page = screen.getByTestId('community-page');
    expect(page.className).toMatch(/canvas/);
    expect(page.firstElementChild.className).toMatch(/canvasContainer|canvas-container/);
    expect(await screen.findByRole('link', { name: /Health/ })).toBeInTheDocument();
    expect(screen.queryByText('No values yet')).not.toBeInTheDocument();
  });
});

describe('log in from the landing page (B-047)', () => {
  test('a successful login opens the app, whose header has the app nav incl. Community', async () => {
    fetch.mockImplementation(((base) => (url) => {
      if (url === `${API}/auth/login`) return jsonResponse(PROFILE);
      if (url === `${API}/me/entitlements`) return jsonResponse({ features: {}, roles: ['premium'], flags: { social: true } });
      return base(url);
    })(fetch.getMockImplementation()));
    visit('/');
    render(<App />);
    userEvent.click((await screen.findAllByText('Log in'))[0]);
    userEvent.type(await screen.findByPlaceholderText('Email'), 'ada@example.com');
    userEvent.type(screen.getByPlaceholderText('Password'), 'pw{enter}');
    await waitFor(() => expect(window.location.pathname).toBe('/app'));
    expect((await screen.findAllByRole('link', { name: 'Community' }))[0]).toBeInTheDocument();
  });

  test('a session restored on page load stays on the landing page', async () => {
    signedIn();
    visit('/');
    render(<App />);
    expect(await screen.findByText('Keep improving')).toBeInTheDocument();
    expect(window.location.pathname).toBe('/');
  });
});
