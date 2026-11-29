import { act, render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useAuth } from '../../context/AuthContext';
import LanguageSelector from '../../components/LanguageSelector';
import { LANGUAGE_PATCH_DEBOUNCE_MS } from '../../components/LanguageSync';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import i18n, { LANG_KEY } from '../../i18n';
import { request } from '../../util/api/client';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

let auth;
beforeEach(() => {
  auth = { profile: null, updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
});
afterEach(() => vi.useRealTimers());

const renderSelector = () => render(<FeedbackProvider><LanguageSelector /></FeedbackProvider>);
const pick = async (name) => {
  userEvent.click(screen.getByRole('button', { name: /^(Language|Idioma|Язык): / }));
  await act(async () => { userEvent.click(screen.getByRole('menuitemradio', { name })); });
};

describe('account language sync (I-01.06)', () => {
  test('before login the device choice is used and nothing is PATCHed', async () => {
    vi.useFakeTimers();
    localStorage.setItem(LANG_KEY, 'es');
    await act(async () => { await i18n.changeLanguage('es'); });
    renderSelector();
    expect(screen.getByRole('button', { name: 'Idioma: Español, ES' })).toBeInTheDocument();
    await pick('Русский');
    act(() => vi.advanceTimersByTime(LANGUAGE_PATCH_DEBOUNCE_MS * 2));
    expect(auth.updateProfile).not.toHaveBeenCalled();
    expect(localStorage.getItem(LANG_KEY)).toBe('ru');
  });

  test('on login / session restore the account language wins and is remembered locally', async () => {
    localStorage.setItem(LANG_KEY, 'es');
    const { rerender } = renderSelector();
    auth = { ...auth, profile: { ...PROFILE, language: 'ru' } };
    await act(async () => { rerender(<FeedbackProvider><LanguageSelector /></FeedbackProvider>); });
    expect(i18n.language).toBe('ru');
    expect(document.documentElement.lang).toBe('ru');
    expect(localStorage.getItem(LANG_KEY)).toBe('ru');
  });

  test('signed in: a change is PATCHed once, debounced, with the language code', async () => {
    vi.useFakeTimers();
    auth = { ...auth, profile: { ...PROFILE, language: 'en' } };
    renderSelector();
    await pick('Русский');
    await pick('Español');
    act(() => vi.advanceTimersByTime(LANGUAGE_PATCH_DEBOUNCE_MS - 1));
    expect(auth.updateProfile).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1));
    expect(auth.updateProfile).toHaveBeenCalledTimes(1);
    expect(auth.updateProfile).toHaveBeenCalledWith('u1', PROFILE.token, { language: 'es' }, expect.any(Function), expect.any(Function));
  });

  test('a failed PATCH keeps the local choice and shows an error toast', async () => {
    vi.useFakeTimers();
    auth = { ...auth, profile: { ...PROFILE, language: 'en' } };
    auth.updateProfile.mockImplementation((id, token, update, ok, err) => err({ message: 'Server down' }));
    renderSelector();
    await pick('Español');
    act(() => vi.advanceTimersByTime(LANGUAGE_PATCH_DEBOUNCE_MS));
    expect(screen.getByText('Server down')).toBeInTheDocument();
    expect(i18n.language).toBe('es');
  });

  test('API requests send Accept-Language with the active language', async () => {
    fetch.mockResolvedValue({ ok: true, status: 200, json: () => Promise.resolve({}) });
    await act(async () => { await i18n.changeLanguage('ru'); });
    await request('GET', '/anything');
    expect(fetch.mock.calls.at(-1)[1].headers['Accept-Language']).toBe('ru');
    await act(async () => { await i18n.changeLanguage('en'); });
    await request('GET', '/anything');
    expect(fetch.mock.calls.at(-1)[1].headers['Accept-Language']).toBe('en');
  });
});

test('sign-up sends the visitor\'s current language (I-01.06)', async () => {
  const { default: Signup } = await import('../../components/Signup');
  auth = { ...auth, setProfile: vi.fn() };
  await act(async () => { await i18n.changeLanguage('es'); });
  const signup = vi.fn();
  render(<Signup setOpenSignup={vi.fn()} signup={signup} />);
  userEvent.type(screen.getByLabelText('Nombre'), 'Ana');                 // the form is in Spanish now
  userEvent.type(screen.getByLabelText('Correo electrónico'), 'ana@example.com');
  userEvent.type(screen.getByLabelText('Contraseña'), 'correct-Horse-9');
  userEvent.type(screen.getByLabelText('Confirma la contraseña'), 'correct-Horse-9');
  userEvent.click(screen.getByLabelText('Acepto los Términos y condiciones y la Política de privacidad'));
  fireEvent.change(screen.getByLabelText('Fecha de nacimiento'), { target: { value: '1990-06-15' } });
  userEvent.click(screen.getByText('I am not a robot'));
  userEvent.click(screen.getByRole('button', { name: 'Registrarse' }));
  expect(signup.mock.calls[0][0].language).toBe('es');
});
