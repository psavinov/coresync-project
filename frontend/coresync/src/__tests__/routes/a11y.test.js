import axe from 'axe-core';
import { render, screen, within, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import { documentTitle, pageHeading, routeKey } from '../../routes/routeTitles';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }];

// The axe rules this task owns (WCAG 2.4.1, 2.4.2, 1.3.1): landmarks, headings, bypass, title.
const RULES = [
  'bypass', 'document-title', 'page-has-heading-one', 'heading-order', 'empty-heading',
  'landmark-one-main', 'landmark-no-duplicate-main', 'landmark-unique', 'landmark-main-is-top-level',
  'landmark-banner-is-top-level', 'landmark-complementary-is-top-level', 'landmark-no-duplicate-banner', 'region',
];

beforeEach(() => {
  const routes = {
    [`${API}/users/u1/values?all=true`]: VALUES,
    [`${API}/users/u1/goals?all=true`]: [GOAL],
    [`${API}/users/u1/actions?all=true`]: [],
    [`${API}/users/u1/actions/due-today`]: [],
    [`${API}/auth/refresh`]: PROFILE,
    [`${API}/users/u1/report`]: { metrics: { alignment: 70, follow_through: null }, insights: { problems: [], top: [], wins: [] } },
    [`${API}/users/u1/reports?limit=1`]: [],
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
  document.title = 'CoreSync';
});

const visit = (path, signedIn = true) => {
  if (signedIn) localStorage.setItem('coreSyncHasSession', '1');
  window.history.replaceState(null, '', path);
};

async function violations() {
  // iframes: false — jsdom can't message the map iframe. The page-level rules (landmark-one-main,
  // page-has-heading-one, bypass) only ever come back "incomplete" in jsdom, so the tests assert <main> and h1 directly.
  const { violations: found } = await axe.run(document, { iframes: false, runOnly: { type: 'rule', values: RULES } });
  return found.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
}

const h1s = () => [...document.querySelectorAll('h1')].map((h) => h.textContent);

describe('route titles (I-04.03)', () => {
  test('keys, headings and titles per path', () => {
    expect(routeKey('/')).toBe('landing');
    expect(routeKey('/verify-email')).toBe('landing');
    expect(routeKey('/app/values/v1')).toBe('value');
    expect(routeKey('/settings/account')).toBe('settings');
    expect(routeKey('/nope')).toBe('notFound');
    expect(documentTitle('/')).toBe('CoreSync');
    expect(documentTitle('/app')).toBe('Today – CoreSync');
    expect(documentTitle('/app/report')).toBe('Report – CoreSync');
    expect(documentTitle('/app/values/v1')).toBe('Values – CoreSync'); // while the value loads
    expect(documentTitle('/app/values/v1', { value: { title: 'Health' } })).toBe('Health – CoreSync');
    expect(pageHeading('/app/goals/g1', { goal: { title: 'Run' } })).toBe('Run');
  });
});

describe('landmarks, headings and skip link per route (I-04.03)', () => {
  test.each([
    ['/app', 'Today'],
    ['/app/values', 'Values'],
    ['/app/report', 'Report'],
    ['/settings', 'Settings'],
  ])('%s: title, one h1, no axe landmark/heading issues', async (path, name) => {
    visit(path);
    render(<App />);
    (await screen.findAllByRole('link', { name: 'Health' }))[0];
    await waitFor(() => expect(document.title).toBe(`${name} – CoreSync`));
    expect(h1s()).toEqual([name]);
    expect(screen.getAllByRole('main')).toHaveLength(1);
    expect(await violations()).toEqual([]);
  });

  test('a value page is named after the value', async () => {
    visit('/app/values/v2');
    render(<App />);
    await waitFor(() => expect(document.title).toBe('Health – CoreSync'));
    expect(h1s()).toEqual(['Health']);
    expect(await violations()).toEqual([]);
  });

  test('a goal page is named after the goal', async () => {
    visit('/app/goals/g1');
    render(<App />);
    await waitFor(() => expect(document.title).toBe(`${GOAL.title} – CoreSync`));
    expect(h1s()).toEqual([GOAL.title]);
  });

  test('landing and 404 pages', async () => {
    visit('/', false);
    const { unmount } = render(<App />);
    expect(await screen.findByText('Welcome to CoreSync')).toBeInTheDocument();
    expect(document.title).toBe('CoreSync');
    expect(h1s()).toEqual(['Welcome to CoreSync']);
    expect(screen.getAllByRole('main')).toHaveLength(1);
    expect(await violations()).toEqual([]);
    unmount();

    visit('/nope', false);
    render(<App />);
    expect(await screen.findByText('Page not found')).toBeInTheDocument();
    expect(document.title).toBe('Page not found – CoreSync');
    expect(h1s()).toEqual(['Page not found']);
    expect(screen.getAllByRole('main')).toHaveLength(1);
    expect(await violations()).toEqual([]);
  });

  test('"Skip to content" is the first tab stop and moves focus to <main>', async () => {
    visit('/app/values');
    render(<App />);
    (await screen.findAllByRole('link', { name: 'Health' }))[0];
    userEvent.tab();
    const skip = screen.getByRole('link', { name: 'Skip to content' });
    expect(skip).toHaveFocus();
    userEvent.click(skip);
    expect(document.getElementById('content')).toHaveFocus();
    expect(screen.getByRole('main')).toBe(document.getElementById('content'));
  });

  test('every nav is labelled and dialogs title themselves with a real h2', async () => {
    visit('/app/report');
    const { unmount } = render(<App />);
    expect(await screen.findByRole('heading', { level: 2, name: 'Summary' })).toBeInTheDocument();   // a page now (I-02.09)
    expect(screen.queryByRole('dialog')).toBeNull();
    const navs = [...document.querySelectorAll('nav')];
    expect(navs.length).toBeGreaterThan(0);
    navs.forEach((nav) => expect(nav).toHaveAttribute('aria-label'));
    unmount();
    visit('/settings');
    render(<App />);
    const dialog = await screen.findByRole('dialog');
    expect(document.getElementById('settings-title').tagName).toBe('H2');
    expect(dialog).toHaveAttribute('aria-labelledby', 'settings-title');
  });
});

test('the axe check does flag content outside landmarks (control)', async () => {
  document.body.innerHTML = '<div><h3>Orphan</h3><p>Outside any landmark</p></div>';
  const ids = (await violations()).map((v) => v.split(':')[0]);
  expect(ids).toContain('region');
  document.body.innerHTML = '';
});
