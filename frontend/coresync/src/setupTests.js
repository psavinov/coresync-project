// The translation layer (I-01.03) for every test, including components rendered without <App/>.
import './i18n';
// Vitest setup: jest-dom matchers, third-party stand-ins, per-test storage/fetch reset.
// REACT_APP_* test values are defined in vite.config.js (`test.env`).
import '@testing-library/jest-dom/vitest';
import { afterEach, beforeEach, vi } from 'vitest';

// Third-party widgets that need a real browser / network are replaced with
// light stand-ins. Tests reach them via `import * as googleOAuth from '@react-oauth/google'`.
vi.mock('@react-oauth/google', async () => {
  const React = await import('react');
  const googleLoginTrigger = vi.fn();
  return {
    GoogleOAuthProvider: ({ children }) => React.createElement(React.Fragment, null, children),
    GoogleLogin: ({ onSuccess, onError, theme }) => React.createElement('div', { 'data-testid': 'google-login', 'data-theme': theme },
      React.createElement('button', { type: 'button', onClick: () => onSuccess({ credential: 'google-credential' }) }, 'Google success'),
      React.createElement('button', { type: 'button', onClick: () => onError() }, 'Google failure')),
    // Plain function (not vi.fn) so `mockReset` doesn't wipe it.
    useGoogleLogin: (options) => {
      googleLoginTrigger.options = options;
      return googleLoginTrigger;
    },
    __googleLoginTrigger: googleLoginTrigger,
  };
});

vi.mock('./components/common/BotCheck', async (importOriginal) => {
  const React = await import('react');
  const actual = await importOriginal();
  return {
    ...actual,
    default: ({ onChange }) => React.createElement('button', { type: 'button', onClick: () => onChange('altcha-payload') }, 'I am not a robot'),
  };
});

vi.mock('html2pdf.js', () => {
  const chain = { save: vi.fn() };
  chain.from = (element) => { chain.element = element; return chain; };
  const html2pdf = () => chain;
  html2pdf.chain = chain;
  return { default: html2pdf };
});

Element.prototype.scrollIntoView = vi.fn();

beforeEach(() => {
  window.history.replaceState(null, '', '/');   // BrowserRouter reads the jsdom URL; start every test at /
  sessionStorage.clear();
  localStorage.clear();
  global.fetch = vi.fn();
});

afterEach(() => {
  vi.useRealTimers();
});

// I-01.03: a test that switches language must not leak it into the next one.
afterEach(async () => {
  const { default: i18n } = await import('./i18n');
  if (i18n.language !== 'en') await i18n.changeLanguage('en');
});
