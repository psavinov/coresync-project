/**
 * I-01.07: the landing page, header and log-in / sign-up dialogs take every visible string from the catalogues.
 * A fake "ru" catalogue marks each EN string with "[ru] "; after switching, any unmarked text in those screens is a
 * hard-coded string (allowed: data, brand, language names, and the test doubles for Google and the bot check).
 */
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../App';
import i18n from '../../i18n';
import { LEGAL_ENTITY, formatAddress } from '../../legal/entity';

const MARK = '[ru] ';
// <Trans> strings (I-14.17) render one text node per segment: mark the text after every tag as well.
const markText = (value) => MARK + value.replace(/(<\/?\w+>)(\s*)(?=[^<\s])/g, `$1$2${MARK}`);
const mark = (value) => (typeof value === 'string' ? markText(value) : Object.fromEntries(Object.entries(value).map(([k, v]) => [k, mark(v)])));
const ALLOWED = new Set([
  'CoreSync', LEGAL_ENTITY.name, LEGAL_ENTITY.address.street, formatAddress({ ...LEGAL_ENTITY.address, street: '' }),
  LEGAL_ENTITY.email, 'English', 'Русский', 'Español', 'ru',
  'Google success', 'Google failure', 'I am not a robot',   // setupTests doubles
]);

beforeAll(() => {
  for (const ns of ['common', 'landing', 'auth']) {
    i18n.addResourceBundle('ru', ns, mark(i18n.getResourceBundle('en', ns)), true, true);
  }
});
afterAll(() => {
  for (const ns of ['common', 'landing', 'auth']) i18n.removeResourceBundle('ru', ns);
});

function unmarkedText(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const found = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.trim();
    if (!text || !/[A-Za-zА-я]/.test(text) || ALLOWED.has(text) || text.startsWith(MARK.trim())) continue;
    if (node.parentElement.closest('[aria-hidden="true"], svg, .visually-hidden-focusable')) continue;
    found.push(text);
  }
  const attrs = [...root.querySelectorAll('[aria-label], [placeholder], [title]')].flatMap((el) => ['aria-label', 'placeholder', 'title']
    .map((a) => el.getAttribute(a)).filter((v) => v && /[A-Za-z]/.test(v) && !v.startsWith(MARK) && !ALLOWED.has(v)));
  return [...found, ...attrs];
}

test('RU smoke render: landing, header, log-in and sign-up have no hard-coded English (I-01.07)', async () => {
  render(<App />);
  await act(async () => { await i18n.changeLanguage('ru'); });
  expect(await screen.findByText(`${MARK}Welcome to CoreSync`)).toBeInTheDocument();
  expect(document.documentElement.lang).toBe('ru');

  for (const id of ['header', 'main', 'about', 'contact']) {
    expect([id, unmarkedText(document.getElementById(id))]).toEqual([id, []]);
  }

  userEvent.click(screen.getByText(`${MARK}Log in`, { selector: 'header *' }));
  const login = await screen.findByRole('dialog', { name: `${MARK}Log in to CoreSync` });
  expect(unmarkedText(login)).toEqual([]);

  userEvent.click(screen.getByText(`${MARK}Sign up`, { selector: '[role="dialog"] *' }));
  const signup = await screen.findByRole('dialog', { name: `${MARK}Create your account` });
  expect(unmarkedText(signup)).toEqual([]);
});
