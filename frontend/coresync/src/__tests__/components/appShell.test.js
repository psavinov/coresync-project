import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { addTargetFor, APP_NAV } from '../../components/shell/navItems';
import { SIDEBAR_KEY } from '../../components/shell/ValuesSidebar';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values?all=true`]: VALUES,
    [`${API}/users/u1/goals?all=true`]: [GOAL],
    [`${API}/users/u1/actions?all=true`]: [],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/auth/refresh`]: PROFILE,
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
});

const visit = (path) => window.history.replaceState(null, '', path);
const openApp = async (path) => {
  localStorage.setItem('coreSyncHasSession', '1');
  visit(path);
  const utils = render(<App />);
  await screen.findByRole('navigation', { name: 'App sections' });
  return utils;
};
const tabBar = () => within(screen.getByRole('navigation', { name: 'App sections' }));
const headerNav = () => within(screen.getByRole('navigation', { name: 'Main' }));
const sidebar = () => within(screen.getByRole('navigation', { name: 'Your values' }));

describe('app shell (I-04.02)', () => {
  test('in the app the header offers Today · Values · Report instead of the landing sections', async () => {
    await openApp('/app/report');
    expect(headerNav().getByRole('link', { name: 'Report' })).toHaveAttribute('aria-current', 'page');
    expect(headerNav().getByRole('link', { name: 'Today' })).not.toHaveAttribute('aria-current');
    expect(headerNav().queryByText('About')).toBeNull();
    userEvent.click(headerNav().getByRole('link', { name: 'Values' }));
    await waitFor(() => expect(window.location.pathname).toBe('/app/values'));
  });

  test('the landing page keeps Home · About · Contact and has no tab bar', async () => {
    render(<App />);
    expect(await screen.findByText('Welcome to CoreSync')).toBeInTheDocument();
    expect(headerNav().getByText('About')).toBeInTheDocument();
    expect(screen.queryByRole('navigation', { name: 'App sections' })).toBeNull();
  });

  test('bottom tab bar: four tabs, a goal screen counts as Values, tabs navigate', async () => {
    await openApp('/app/goals/g1');
    const tabs = tabBar().getAllByRole('link');
    expect(tabs.map((tab) => tab.textContent)).toEqual(['Today', 'Values', 'Report', 'Profile']);
    expect(tabBar().getByRole('link', { name: 'Values' })).toHaveAttribute('aria-current', 'page');
    userEvent.click(tabBar().getByRole('link', { name: 'Profile' }));
    await waitFor(() => expect(window.location.pathname).toBe('/settings/profile'));   // I-05.16: /settings opens the first tab
    expect(tabBar().getByRole('link', { name: 'Profile' })).toHaveAttribute('aria-current', 'page');
  });

  test('sidebar lists values with colour dots and switches value', async () => {
    await openApp('/app/values/v1');
    await sidebar().findByRole('link', { name: 'Health' });
    const links = sidebar().getAllByRole('link').filter((link) => link.getAttribute('href').startsWith('/app/values/'));
    expect(links.map((link) => link.textContent)).toEqual([VALUE.title, 'Health']); // most important first, like the canvas
    expect(links[1].querySelector('.dot')).not.toBeNull();
    expect(links[1].closest('li').style.getPropertyValue('--value-fill').toLowerCase()).toBe('#00ff00');
    expect(sidebar().getByRole('link', { name: VALUE.title })).toHaveAttribute('aria-current', 'page');
    userEvent.click(sidebar().getByRole('link', { name: 'Health' }));
    await waitFor(() => expect(window.location.pathname).toBe('/app/values/v2'));
    expect(sidebar().getByRole('link', { name: 'Health' })).toHaveAttribute('aria-current', 'page');
  });

  test('sidebar collapses to a rail of dots and remembers it', async () => {
    await openApp('/app/values');
    await sidebar().findByRole('link', { name: 'Health' });
    const toggle = sidebar().getByRole('button', { name: 'Collapse values sidebar' });
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    userEvent.click(toggle);
    expect(localStorage.getItem(SIDEBAR_KEY)).toBe('closed');
    expect(sidebar().getByRole('button', { name: 'Expand values sidebar' })).toHaveAttribute('aria-expanded', 'false');
    // Titles stay as accessible names in the rail.
    expect(sidebar().getByRole('link', { name: 'Health' })).toBeInTheDocument();
    expect(sidebar().queryByRole('heading', { name: 'Values' })).toBeNull();
  });

  test('a goal screen marks the goal\'s value in the sidebar', async () => {
    await openApp('/app/goals/g1');
    await waitFor(() => expect(sidebar().getByRole('link', { name: VALUE.title })).toHaveAttribute('aria-current', 'true'));
    expect(await sidebar().findByRole('link', { name: GOAL.title })).toHaveAttribute('aria-current', 'page');
  });

  test('[B-001] the header is a solid band on app pages (transparent only over the landing photo)', async () => {
    await openApp('/app/values');
    expect(document.getElementById('header').className).not.toMatch(/header-transparent/);
  });

  test('[B-005] values show their goal count and expand to their goals, sub-goals indented', async () => {
    await openApp('/app/values/v2');
    await sidebar().findByRole('link', { name: 'Health' });
    const family = sidebar().getByRole('link', { name: VALUE.title }).closest('li');
    expect(within(family).getByText('1 goal')).toBeInTheDocument();
    const toggle = within(family).getByRole('button', { name: `Show goals of ${VALUE.title}` });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    userEvent.click(toggle);
    expect(within(family).getByRole('button', { name: `Hide goals of ${VALUE.title}` })).toHaveAttribute('aria-expanded', 'true');
    const goal = within(family).getByRole('link', { name: GOAL.title });
    expect(goal).toHaveAttribute('href', `/app/goals/${GOAL._id}`);
    userEvent.click(goal);
    await waitFor(() => expect(window.location.pathname).toBe(`/app/goals/${GOAL._id}`));
  });

  test('floating "+" is not on Today; adds a value on the grid', async () => {
    const { unmount } = await openApp('/app');
    (await screen.findAllByRole('link', { name: 'Health' }))[0];
    expect(screen.queryByRole('button', { name: /^Add (value|goal|sub-goal)$/ })).toBeNull();
    unmount();
    await openApp('/app/values');
    (await screen.findAllByRole('link', { name: 'Health' }))[0];
    userEvent.click(screen.getByRole('button', { name: 'Add value' }));
    expect(await screen.findByText('New value')).toBeInTheDocument();
  });

  test('floating "+" adds a goal under a value and a child goal on a goal screen', async () => {
    const { unmount } = await openApp('/app/values/v1');
    await screen.findByText('Hide achieved goals'); // the goals view is open (the h1 names the goal earlier)
    userEvent.click(screen.getByRole('button', { name: 'Add goal' }));
    expect(await screen.findByText('New goal')).toBeInTheDocument();
    unmount();
    await openApp('/app/goals/g1');
    await screen.findByRole('heading', { name: 'Sub-goals' });                // the goal page is open
    userEvent.click(screen.getByTitle('Add sub-goal'));                       // the floating "+", not the page button
    expect(await screen.findByText('New goal')).toBeInTheDocument();
  });
});

describe('shell navigation model', () => {
  test('active matching per path', () => {
    const active = (path) => APP_NAV.filter((item) => item.match(path)).map((item) => item.key);
    expect(active('/app')).toEqual(['today']);
    expect(active('/app/values/v1')).toEqual(['values']);
    expect(active('/app/goals/g1')).toEqual(['values']);
    expect(active('/app/report')).toEqual(['report']);
    expect(active('/settings/account')).toEqual(['profile']);
  });

  test('"+" target per screen', () => {
    expect(addTargetFor('/app')).toBeNull();
    expect(addTargetFor('/app/report')).toBeNull();
    expect(addTargetFor('/app/values').kind).toBe('value');
    expect(addTargetFor('/app/values/v1').kind).toBe('goal');
    expect(addTargetFor('/app/goals/g1').kind).toBe('child');
  });
});

describe('touch targets are at least 44 × 44 px (I-04.02)', () => {
  const css = (file) => readFileSync(resolve(__dirname, '../../..', file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  /** Declarations of the first rule whose selector list contains `selector` exactly. */
  const rule = (source, selector) => {
    const re = /([^{}]+)\{([^}]*)\}/g;
    let match;
    while ((match = re.exec(source))) {
      if (match[1].split(',').map((s) => s.trim()).includes(selector)) return match[2];
    }
    throw new Error(`no rule for ${selector}`);
  };
  const px = (decls, prop) => {
    const m = decls.match(new RegExp(`(?:^|;|\\s)${prop}:\\s*(\\d+)px`));
    return m ? Number(m[1]) : 0;
  };
  const size = (decls) => ({
    w: Math.max(px(decls, 'min-width'), px(decls, 'width')),
    h: Math.max(px(decls, 'min-height'), px(decls, 'height')),
  });

  test.each([
    ['src/components/shell/Shell.module.css', '.tab'],
    ['src/components/shell/Shell.module.css', '.fab'],
    ['src/components/shell/Shell.module.css', '.sidebar-toggle'],
    ['src/components/shell/Shell.module.css', '.sidebar-link'],
    ['src/components/Header.module.css', '.nav :global(.cs-nav-item):not(.btn-top)'],
    ['src/components/Header.module.css', '.btn-top'],
    ['src/components/Header.module.css', '.menu-toggle'],
    ['src/components/Header.module.css', '.notifications-icon:global(.btn)'],
    ['src/components/Header.module.css', '.theme-item :global(.cs-theme-toggle)'],
    ['src/components/ProfileBar.module.css', '.profile-bar'],
  ])('%s %s', (file, selector) => {
    const { w, h } = size(rule(css(file), selector));
    // Header text links and the Log in / Sign up buttons are as wide as their label; only their height needs a floor.
    if (!selector.includes('cs-nav-item') && selector !== '.btn-top') expect(w).toBeGreaterThanOrEqual(44);
    expect(h).toBeGreaterThanOrEqual(44);
  });
});
