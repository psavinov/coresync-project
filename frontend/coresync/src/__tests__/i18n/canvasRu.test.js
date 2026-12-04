/**
 * I-01.08: canvas screens and editors take every string from the catalogues, and counts use CLDR plurals.
 */
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import i18n from '../../i18n';
import { ACTION, GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';

test('RU plurals: 1 цель, 2 цели, 5 целей, 21 цель (I-01.08 acceptance)', () => {
  // Merged into the marked RU canvas bundle of the smoke test below (removed in afterAll).
  i18n.addResourceBundle('ru', 'canvas', {
    goal: { count_one: '{{count}} цель', count_few: '{{count}} цели', count_many: '{{count}} целей', count_other: '{{count}} цели' },
  }, true, true);
  const t = i18n.getFixedT('ru', 'canvas');
  expect(t('goal.count', { count: 1 })).toBe('1 цель');
  expect(t('goal.count', { count: 2 })).toBe('2 цели');
  expect(t('goal.count', { count: 5 })).toBe('5 целей');
  expect(t('goal.count', { count: 21 })).toBe('21 цель');
});

const MARK = '[ru] ';
const mark = (value) => (typeof value === 'string' ? MARK + value : Object.fromEntries(Object.entries(value).map(([k, v]) => [k, mark(v)])));
const NAMESPACES = ['common', 'canvas', 'auth', 'landing'];
// Data the user typed (value and goal titles, targets, action summaries), brand and the colour preview sample.
const DATA = new Set([VALUE.title, 'Health', GOAL.title, GOAL.min, GOAL.mid, GOAL.max, ACTION.summary, 'CoreSync', 'Aa', 'ru',
  'English', 'Русский', 'Español', PROFILE.name]);

function unmarked(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const found = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.trim();
    if (!text || !/[A-Za-z]{2}/.test(text) || DATA.has(text) || text.startsWith(MARK.trim())) continue;
    if (node.parentElement.closest('[aria-hidden="true"], svg, .rdp, figure, .swatch')) continue;
    found.push(text);
  }
  const attrs = [...root.querySelectorAll('[aria-label], [placeholder]')]
    .flatMap((el) => ['aria-label', 'placeholder'].map((a) => el.getAttribute(a)))
    .filter((v) => v && /[A-Za-z]{2}/.test(v) && !v.startsWith(MARK) && !DATA.has(v) && !/^#|^[A-Z][a-z]+$/.test(v));
  return [...found, ...attrs];
}

beforeAll(() => {
  for (const ns of NAMESPACES) i18n.addResourceBundle('ru', ns, mark(i18n.getResourceBundle('en', ns)), true, true);
});
afterAll(() => {
  for (const ns of NAMESPACES) i18n.removeResourceBundle('ru', ns);
});

test('RU smoke: goals view, value / goal / action editors have no hard-coded English (I-01.08)', async () => {
  const routes = {
    'http://api.test/api/v1/users/u1/values?all=true': [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2, color: '#00ff00' }],
    'http://api.test/api/v1/users/u1/goals?all=true': [GOAL],
    'http://api.test/api/v1/users/u1/actions?all=true': [ACTION],
    'http://api.test/api/v1/users/u1/actions/due-today': [],
    'http://api.test/api/v1/auth/refresh': PROFILE,
  };
  fetch.mockImplementation((url) => (url in routes ? jsonResponse(routes[url]) : jsonResponse({}, { ok: false, status: 404 })));
  localStorage.setItem('coreSyncHasSession', '1');
  window.history.replaceState(null, '', '/app/values/v1');
  render(<App />);
  await act(async () => { await i18n.changeLanguage('ru'); });
  await screen.findByText(`${MARK}Hide achieved goals`);
  expect(unmarked(document.getElementById('canvas'))).toEqual([]);

  userEvent.click(screen.getByRole('button', { name: `${MARK}Add goal` }));
  const goalEditor = await screen.findByRole('dialog', { name: `${MARK}New goal` });
  expect(unmarked(goalEditor)).toEqual([]);
  userEvent.keyboard('{Escape}');

  // Action editors live on the goal page (/app/values/:id is the goal tree since I-04.08).
  window.history.pushState(null, '', '/app/goals/g1');
  await act(async () => { window.dispatchEvent(new PopStateEvent('popstate')); });
  userEvent.click((await screen.findAllByRole('button', { name: new RegExp(`^\\[ru\\] Add action for`) }))[0]);
  const actionEditor = await screen.findByRole('dialog', { name: `${MARK}New action` });
  expect(unmarked(actionEditor)).toEqual([]);
  userEvent.keyboard('{Escape}');

  window.history.pushState(null, '', '/app/values');
  await act(async () => { window.dispatchEvent(new PopStateEvent('popstate')); });
  userEvent.click(await screen.findByRole('button', { name: `${MARK}Add value` }));
  const valueEditor = await screen.findByRole('dialog', { name: `${MARK}New value` });
  expect(unmarked(valueEditor)).toEqual([]);
});

test('the detector does report hard-coded text (control)', () => {
  const div = document.createElement('div');
  div.innerHTML = `<p>Hard coded</p><p>${MARK}fine</p><button aria-label="Close dialog"></button><span>${VALUE.title}</span>`;
  expect(unmarked(div)).toEqual(['Hard coded', 'Close dialog']);
});
