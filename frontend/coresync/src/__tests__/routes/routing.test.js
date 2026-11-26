import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test';
// Value titles also appear in the shell's values sidebar (I-04.02): match the canvas card only.
const CARD = { selector: '.canvas-node-title' };
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values`]: VALUES,
    [`${API}/users/u1/goals`]: [GOAL],
    [`${API}/users/u1/actions`]: [],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/default_values`]: [],
    [`${API}/auth/refresh`]: PROFILE,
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

  test('opening goals from the grid pushes /app/values/:id', async () => {
    signedIn();
    visit('/app');
    const { container } = render(<App />);
    await screen.findByText('Health', CARD);   // /app (Today) still shows the canvas until I-04.15
    userEvent.click(container.querySelectorAll('.open-goals-handler.cs-icon-arrow-out')[0]);
    await waitFor(() => expect(window.location.pathname).toMatch(/^\/app\/values\/v\d$/));
  });

  test('/app/report shows the report', async () => {
    signedIn();
    visit('/app/report');
    render(<App />);
    expect(await screen.findByText(/Report for/)).toBeInTheDocument();
  });

  test('/settings shows the settings dialog over the canvas', async () => {
    signedIn();
    visit('/settings');
    render(<App />);
    expect((await screen.findAllByRole('link', { name: 'Health' }))[0]).toBeInTheDocument();
    expect(document.querySelector('.settings-modal')).not.toBeNull();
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
