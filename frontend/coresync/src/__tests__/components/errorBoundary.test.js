import { fireEvent, render, screen } from '@testing-library/react';
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom';
import ErrorBoundary, { isStaleBuild } from '../../components/common/ErrorBoundary';
import { reportError } from '../../util/errorReporter';
import { installStaleBuildReload } from '../../util/staleBuild';
import i18n from '../../i18n';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../util/errorReporter', () => ({ reportError: vi.fn() }));

function Broken({ error }) { throw error; }

function renderAt(error) {
  return render(
    <MemoryRouter initialEntries={['/broken']}>
      <Link to="/fine">elsewhere</Link>
      <ErrorBoundary>
        <Routes>
          <Route path="/broken" element={<Broken error={error} />} />
          <Route path="/fine" element={<p>All good</p>} />
        </Routes>
      </ErrorBoundary>
    </MemoryRouter>,
  );
}

beforeEach(() => { vi.spyOn(console, 'error').mockImplementation(() => {}); reportError.mockClear(); });
afterEach(() => { console.error.mockRestore(); i18n.changeLanguage('en'); });

test('a render error shows a translated page with a way forward, reports it, and navigating away recovers', async () => {
  const { container } = renderAt(new TypeError('x is undefined'));
  expect(screen.getByRole('alert')).toHaveTextContent('Something went wrong');
  expect(screen.getByRole('button', { name: 'Reload' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Go to the home page' })).toHaveAttribute('href', '/');
  expect(reportError).toHaveBeenCalledWith(expect.objectContaining({ message: 'x is undefined' }));
  expect(await axeViolations(container)).toEqual([]);
  fireEvent.click(screen.getByRole('link', { name: 'elsewhere' }));
  expect(screen.getByText('All good')).toBeInTheDocument();
});

test('a chunk missing after a deploy asks for a reload and is not reported', () => {
  renderAt(new TypeError('Failed to fetch dynamically imported module: https://x/assets/Report-abc.js'));
  expect(screen.getByRole('alert')).toHaveTextContent('CoreSync has been updated');
  expect(reportError).not.toHaveBeenCalled();
});

test.each([['es', 'Algo salió mal', 'Recargar'], ['ru', 'Что-то пошло не так', 'Перезагрузить']])('%s', async (lang, title, reload) => {
  await i18n.changeLanguage(lang);
  renderAt(new Error('boom'));
  expect(screen.getByRole('alert')).toHaveTextContent(title);
  expect(screen.getByRole('button', { name: reload })).toBeInTheDocument();
});

test('isStaleBuild recognises the browsers\' messages', () => {
  expect(isStaleBuild(new TypeError('Importing a module script failed.'))).toBe(true);
  expect(isStaleBuild(new TypeError('error loading dynamically imported module'))).toBe(true);
  expect(isStaleBuild(new Error('boom'))).toBe(false);
});

test('a failed preload reloads once a minute at most', () => {
  const listeners = {};
  const store = {};
  const win = {
    addEventListener: (name, fn) => { listeners[name] = fn; },
    sessionStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = v; } },
    location: { reload: vi.fn() },
  };
  installStaleBuildReload(win);
  const event = () => ({ preventDefault: vi.fn() });
  const first = event();
  listeners['vite:preloadError'](first);
  expect(first.preventDefault).toHaveBeenCalled();
  expect(win.location.reload).toHaveBeenCalledTimes(1);
  const second = event();
  listeners['vite:preloadError'](second);
  expect(second.preventDefault).not.toHaveBeenCalled();
  expect(win.location.reload).toHaveBeenCalledTimes(1);
});

test('offline, a failed preload does not reload (the blank offline page would replace the app)', () => {
  const listeners = {};
  const win = {
    addEventListener: (name, fn) => { listeners[name] = fn; },
    navigator: { onLine: false },
    sessionStorage: { getItem: () => null, setItem: vi.fn() },
    location: { reload: vi.fn() },
  };
  installStaleBuildReload(win);
  const event = { preventDefault: vi.fn() };
  listeners['vite:preloadError'](event);
  expect(win.location.reload).not.toHaveBeenCalled();
  expect(event.preventDefault).not.toHaveBeenCalled();
});
