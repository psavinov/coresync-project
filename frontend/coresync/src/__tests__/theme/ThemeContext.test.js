import React from 'react';
import { act, render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useAuth } from '../../context/AuthContext';
import { PATCH_DEBOUNCE_MS, ThemeProvider, useTheme } from '../../theme/ThemeContext';
import ThemeSwitcher from '../../theme/ThemeSwitcher';
import { THEME_STORAGE_KEY } from '../../theme/headScript';
import Signup from '../../components/Signup';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const root = document.documentElement;
let auth;
let media;

/** Controllable prefers-color-scheme. */
function mockSystem(dark) {
  const listeners = new Set();
  media = {
    matches: dark,
    addEventListener: (type, fn) => listeners.add(fn),
    removeEventListener: (type, fn) => listeners.delete(fn),
    set(next) { this.matches = next; listeners.forEach((fn) => fn({ matches: next })); },
  };
  window.matchMedia = vi.fn(() => media);
}

function Probe() {
  const { preference, resolved, setPreference, syncError } = useTheme();
  return (
    <div>
      <output data-testid="pref">{preference}</output>
      <output data-testid="resolved">{resolved}</output>
      {syncError && <output data-testid="error">sync failed</output>}
      {['light', 'dark', 'system'].map((p) => <button key={p} type="button" onClick={() => setPreference(p)}>{`set-${p}`}</button>)}
    </div>
  );
}

const renderTheme = (ui = <Probe />) => render(<ThemeProvider>{ui}</ThemeProvider>);
const pref = () => screen.getByTestId('pref').textContent;
const resolved = () => screen.getByTestId('resolved').textContent;

beforeEach(() => {
  auth = { profile: null, updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
  mockSystem(false);
  root.removeAttribute('data-bs-theme');
  root.classList.remove('cs-theme-switching');
});

describe('ThemeProvider (I-09.20, resolution rules §9.7.6)', () => {
  test('anonymous visitor: localStorage value is used', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'dark');
    renderTheme();
    expect(pref()).toBe('dark');
    expect(root.getAttribute('data-bs-theme')).toBe('dark');
    expect(root.getAttribute('data-theme-pref')).toBe('dark');
  });

  test('anonymous visitor: nothing (or garbage) stored → system', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'neon');
    mockSystem(true);
    renderTheme();
    expect(pref()).toBe('system');
    expect(resolved()).toBe('dark');
  });

  test('system follows prefers-color-scheme live', () => {
    renderTheme();
    expect(resolved()).toBe('light');
    act(() => media.set(true));
    expect(resolved()).toBe('dark');
    expect(root.getAttribute('data-bs-theme')).toBe('dark');
  });

  test('an explicit choice ignores the OS setting', () => {
    renderTheme();
    userEvent.click(screen.getByText('set-light'));
    act(() => media.set(true));
    expect(resolved()).toBe('light');
  });

  test('a change applies immediately and is saved locally; anonymous users never PATCH', () => {
    vi.useFakeTimers();
    renderTheme();
    userEvent.click(screen.getByText('set-dark'));
    expect(root.getAttribute('data-bs-theme')).toBe('dark');
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
    act(() => vi.advanceTimersByTime(PATCH_DEBOUNCE_MS * 2));
    expect(auth.updateProfile).not.toHaveBeenCalled();
  });

  test('transitions are suppressed for one tick while switching', () => {
    vi.useFakeTimers();
    renderTheme();
    expect(root.classList.contains('cs-theme-switching')).toBe(false);   // not on first paint
    userEvent.click(screen.getByText('set-dark'));
    expect(root.classList.contains('cs-theme-switching')).toBe(true);
    act(() => vi.advanceTimersByTime(1));
    expect(root.classList.contains('cs-theme-switching')).toBe(false);
  });

  test('the browser theme-color follows the resolved theme', () => {
    document.head.insertAdjacentHTML('beforeend', '<meta name="theme-color" content="#F6F7F9">');
    renderTheme();
    userEvent.click(screen.getByText('set-dark'));
    expect(document.querySelector('meta[name="theme-color"]').getAttribute('content')).toBe('#0F172A');
    document.querySelector('meta[name="theme-color"]').remove();
  });

  test('signed in: changes are PATCHed once, debounced, with the preference (never the resolved value)', () => {
    vi.useFakeTimers();
    auth.profile = { ...PROFILE, theme: 'light' };
    renderTheme();
    userEvent.click(screen.getByText('set-dark'));
    userEvent.click(screen.getByText('set-system'));
    act(() => vi.advanceTimersByTime(PATCH_DEBOUNCE_MS - 1));
    expect(auth.updateProfile).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1));
    expect(auth.updateProfile).toHaveBeenCalledTimes(1);
    expect(auth.updateProfile).toHaveBeenCalledWith('u1', 'jwt-token', { theme: 'system' }, expect.any(Function), expect.any(Function));
  });

  test('a failed PATCH keeps the local choice and reports it', () => {
    vi.useFakeTimers();
    auth.profile = { ...PROFILE, theme: 'light' };
    auth.updateProfile.mockImplementation((id, token, update, ok, err) => err({ status: 500 }));
    renderTheme();
    userEvent.click(screen.getByText('set-dark'));
    act(() => vi.advanceTimersByTime(PATCH_DEBOUNCE_MS));
    expect(pref()).toBe('dark');
    expect(screen.getByTestId('error')).toBeInTheDocument();
  });

  test('login / session restore: the account value wins and is written to localStorage', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'light');
    const { rerender } = renderTheme();
    expect(pref()).toBe('light');
    auth = { ...auth, profile: { ...PROFILE, theme: 'dark' } };
    rerender(<ThemeProvider><Probe /></ThemeProvider>);
    expect(pref()).toBe('dark');
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
    expect(auth.updateProfile).not.toHaveBeenCalled();
  });

  test('a pending local change is not overwritten by a profile refresh', () => {
    vi.useFakeTimers();
    auth.profile = { ...PROFILE, theme: 'light' };
    const { rerender } = renderTheme();
    userEvent.click(screen.getByText('set-dark'));
    auth = { ...auth, profile: { ...PROFILE, theme: 'system', token: 'refreshed' } };   // refresh lands before the PATCH
    rerender(<ThemeProvider><Probe /></ThemeProvider>);
    expect(pref()).toBe('dark');
  });

  test('another tab: the storage event applies the change here', () => {
    renderTheme();
    act(() => {
      window.dispatchEvent(new StorageEvent('storage', { key: THEME_STORAGE_KEY, newValue: 'dark' }));
      window.dispatchEvent(new StorageEvent('storage', { key: 'other', newValue: 'light' }));
    });
    expect(pref()).toBe('dark');
  });

  test('logout keeps the last theme in localStorage', () => {
    auth.profile = { ...PROFILE, theme: 'dark' };
    const { rerender } = renderTheme();
    auth = { ...auth, profile: null };
    rerender(<ThemeProvider><Probe /></ThemeProvider>);
    expect(pref()).toBe('dark');
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
  });

  test('sign-up sends the local choice', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'dark');
    auth.setProfile = vi.fn();
    const signup = vi.fn();
    renderTheme(<Signup setOpenSignup={vi.fn()} signup={signup} />);
    userEvent.type(screen.getByLabelText('Name'), 'Ada');
    userEvent.type(screen.getByLabelText('Email'), 'ada@example.com');
    userEvent.type(screen.getByLabelText('Password'), 'pw123456');
    userEvent.type(screen.getByLabelText('Confirm password'), 'pw123456');
    userEvent.click(screen.getByLabelText('I agree to the Terms and Conditions and the Privacy Policy'));
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: '1990-06-15' } });
    userEvent.click(screen.getByText('I am not a robot'));
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup).toHaveBeenCalledWith(expect.objectContaining({ theme: 'dark' }), expect.any(Function), expect.any(Function));
  });

  test('no matchMedia (old browsers): light, no crash', () => {
    window.matchMedia = undefined;
    renderTheme();
    expect(resolved()).toBe('light');
  });
});

describe('<ThemeSwitcher>', () => {
  test('names the current mode, lists the three options and marks the active one', () => {
    mockSystem(true);
    renderTheme(<><ThemeSwitcher /><Probe /></>);
    const toggle = screen.getByRole('button', { name: 'Theme: System (dark)' });
    userEvent.click(toggle);
    const items = screen.getAllByRole('menuitemradio');
    expect(items.map((i) => i.textContent)).toEqual(['Light', 'Dark', 'System']);
    expect(items[2]).toHaveAttribute('aria-checked', 'true');
    userEvent.click(items[0]);
    expect(pref()).toBe('light');
    expect(screen.getByRole('button', { name: 'Theme: Light' })).toBeInTheDocument();
  });
});
