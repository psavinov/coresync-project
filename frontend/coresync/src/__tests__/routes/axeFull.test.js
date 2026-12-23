/**
 * Full axe run (all rules jsdom can evaluate) on the main screens and dialogs (I-04.21).
 * Colour contrast and region need a real browser: I-04.22 runs those with Playwright.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { GOAL, ACTION, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values?all=true`]: VALUES,
    [`${API}/users/u1/goals?all=true`]: [GOAL],
    [`${API}/users/u1/actions?all=true`]: [ACTION],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/auth/refresh`]: PROFILE,
    [`${API}/users/u1/report`]: {
      metrics: { alignment: 64, follow_through: 0.5 }, inputs_summary: { follow_through: { done: 2, expected: 4 } },
      insights: { problems: [], top: [{ code: 'GOALS_OVERDUE', severity: 3, entity_ids: ['g1'], params: { count: 1 }, priority: 12 }], wins: [] },
    },
    [`${API}/users/u1/reports?limit=1`]: [{ id: 'r1', created_at: '2026-11-20T08:00:00', alignment: 60 }],
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
});

const open = async (path, signedIn = true) => {
  if (signedIn) localStorage.setItem('coreSyncHasSession', '1');
  window.history.replaceState(null, '', path);
  const utils = render(<App />);
  if (signedIn) (await screen.findAllByRole('link', { name: 'Health' }))[0];  // the sidebar: values are loaded
  return utils;
};

describe('axe: screens and dialogs (I-04.21)', () => {
  test('landing page', async () => {
    await open('/', false);
    expect(await screen.findByText('Welcome to CoreSync')).toBeInTheDocument();
    expect(await axeViolations()).toEqual([]);
  });

  test('login and sign-up dialogs', async () => {
    await open('/', false);
    userEvent.click((await screen.findAllByText('Log in'))[0]);   // header (DS-17: the hero has one too)
    await screen.findByText('Log in to CoreSync');
    expect(await axeViolations()).toEqual([]);
    userEvent.click(screen.getByText('Close'));
    userEvent.click(screen.getByText('Sign up'));
    await screen.findByText('Create your account');
    expect(await axeViolations()).toEqual([]);
  });

  test('values grid with the shell', async () => {
    await open('/app/values');
    expect(await axeViolations()).toEqual([]);
  });

  test('a value\'s goals', async () => {
    await open('/app/values/v1');
    await screen.findByText('Hide achieved goals');
    expect(await axeViolations()).toEqual([]);
  });

  test('value editor drawer', async () => {
    await open('/app/values');
    userEvent.click(screen.getByRole('button', { name: 'Add value' }));
    await screen.findByText('New value');
    expect(await axeViolations()).toEqual([]);
  });

  test('goal editor drawer', async () => {
    await open('/app/values/v1');
    await screen.findByText('Hide achieved goals');
    userEvent.click(screen.getByRole('button', { name: 'Add goal' }));
    await screen.findByText('New goal');
    expect(await axeViolations()).toEqual([]);
  });

  test('value editor with errors after a failed Save (I-04.12)', async () => {
    await open('/app/values');
    userEvent.click(screen.getByRole('button', { name: 'Add value' }));
    await screen.findByText('New value');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    // The summary's link: the catalogue (not served here) shows an alert of its own.
    const problem = await screen.findByRole('link', { name: 'Choose a value from the catalogue.' });
    expect(problem.closest('[role="alert"]')).toBeInTheDocument();
    expect(await axeViolations()).toEqual([]);
  });

  test('goal page, its action menu and the action editor drawer', async () => {
    await open('/app/goals/g1');
    await screen.findByRole('heading', { name: 'Sub-goals' });
    expect(await axeViolations()).toEqual([]);
    userEvent.click(screen.getAllByRole('button', { name: /^Options for / })[0]);
    expect(await axeViolations()).toEqual([]);
    userEvent.keyboard('{Escape}');
    userEvent.click(screen.getByRole('button', { name: 'Add action for Minimum' }));
    await screen.findByRole('dialog', { name: 'New action' });
    expect(await axeViolations()).toEqual([]);
  });

  test('report and settings', async () => {
    const { unmount } = await open('/app/report');
    await screen.findByRole('heading', { name: 'Next steps' });
    expect(await axeViolations()).toEqual([]);
    unmount();
    await open('/settings');
    expect(await axeViolations()).toEqual([]);
  });

  test('the helper does fail on a missing label (control)', async () => {
    document.body.innerHTML = '<main><h1>x</h1><input type="text"></main>';
    expect((await axeViolations()).map((v) => v.split(':')[0])).toContain('label');
    document.body.innerHTML = '';
  });
});
