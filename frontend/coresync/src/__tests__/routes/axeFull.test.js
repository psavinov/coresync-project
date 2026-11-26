/**
 * Full axe run (all rules jsdom can evaluate) on the main screens and dialogs (I-04.21).
 * Colour contrast and region need a real browser: I-04.22 runs those with Playwright.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { GOAL, ACTION, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

const API = 'http://api.test';
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values`]: VALUES,
    [`${API}/users/u1/goals`]: [GOAL],
    [`${API}/users/u1/actions`]: [ACTION],
    [`${API}/users/u1/notifications`]: [],
    [`${API}/default_values`]: [{ _id: 'd1', title: 'Family', description: 'Family bond' }],
    [`${API}/auth/refresh`]: PROFILE,
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
});

const open = async (path, signedIn = true) => {
  if (signedIn) localStorage.setItem('coreSyncHasSession', '1');
  window.history.replaceState(null, '', path);
  const utils = render(<App />);
  if (signedIn) await screen.findByRole('link', { name: 'Health' });  // the sidebar: values are loaded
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
    userEvent.click(await screen.findByText('Log in'));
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
    await screen.findByText('New Value');
    expect(await axeViolations()).toEqual([]);
  });

  test('goal editor drawer', async () => {
    await open('/app/values/v1');
    await screen.findByText('Hide achieved goals');
    userEvent.click(screen.getByRole('button', { name: 'Add goal' }));
    await screen.findByText('New Goal');
    expect(await axeViolations()).toEqual([]);
  });

  test('value editor with errors after a failed Save (I-04.12)', async () => {
    await open('/app/values');
    userEvent.click(screen.getByRole('button', { name: 'Add value' }));
    await screen.findByText('New Value');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Choose a value from the catalogue.');
    // react-bootstrap-typeahead's combobox misses aria-controls while open: replaced by our own combobox in I-04.18.
    expect(await axeViolations(document.body, { 'aria-required-attr': { enabled: false } })).toEqual([]);
  });

  test('action editor and actions list drawers', async () => {
    await open('/app/values/v1');
    await screen.findByText('Hide achieved goals');
    userEvent.click(screen.getAllByRole('button', { name: 'Add minimum target reminder' })[0]);
    await screen.findByRole('dialog', { name: 'Add action reminder' });
    expect(await axeViolations()).toEqual([]);
    userEvent.keyboard('{Escape}');
    userEvent.click(screen.getAllByRole('button', { name: 'Show minimum target action reminders' })[0]);
    await screen.findByRole('dialog', { name: 'Actions' });
    expect(await axeViolations()).toEqual([]);
  });

  test('report and settings', async () => {
    const { unmount } = await open('/app/report');
    await screen.findByText(/CoreSync Report for/);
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
