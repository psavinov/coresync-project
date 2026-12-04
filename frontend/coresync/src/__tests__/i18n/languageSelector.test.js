import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LanguageSelector, { LANGUAGE_NAMES } from '../../components/LanguageSelector';
import { detectLanguage, LANG_KEY } from '../../i18n';
import App from '../../App';

describe('LanguageSelector (I-01.04)', () => {
  test('announced as "Language: English" with the ISO code visible; options in their own language; flags are decorative', () => {
    render(<LanguageSelector />);
    const toggle = screen.getByRole('button', { name: 'Language: English, EN' });
    expect(toggle).toHaveTextContent('EN');
    userEvent.click(toggle);
    const options = screen.getAllByRole('menuitemradio');
    // Accessible names are the language names alone; the flag is shown but hidden from assistive tech.
    options.forEach((o, i) => expect(o).toHaveAccessibleName(['English', 'Русский', 'Español'][i]));
    expect(options.map((o) => o.textContent)).toEqual(['🇺🇸\u00a0English', '🇷🇺\u00a0Русский', '🇪🇸\u00a0Español']);
    options.forEach((o) => expect(o.querySelector('[aria-hidden="true"]')).toHaveTextContent(/\p{Regional_Indicator}/u));
    expect(options.map((o) => o.getAttribute('lang'))).toEqual(['en', 'ru', 'es']);
    expect(options[0]).toHaveAttribute('aria-checked', 'true');
    expect(Object.values(LANGUAGE_NAMES).join('')).not.toMatch(/\p{Regional_Indicator}/u);
  });

  test('choosing a language switches without reload, sets <html lang> and survives a reload', async () => {
    const onChange = vi.fn();
    render(<LanguageSelector onChange={onChange} />);
    userEvent.click(screen.getByRole('button', { name: 'Language: English, EN' }));
    await act(async () => { userEvent.click(screen.getByRole('menuitemradio', { name: 'Русский' })); });
    await waitFor(() => expect(document.documentElement.lang).toBe('ru'));
    expect(screen.getByRole('button', { name: 'Язык: Русский, RU' })).toHaveTextContent('RU');
    expect(localStorage.getItem(LANG_KEY)).toBe('ru');
    expect(onChange).toHaveBeenCalledWith('ru');
    // "Reload": a fresh detection with the browser saying English still picks the stored choice.
    expect(detectLanguage({ navigatorLanguages: ['en-US'] })).toBe('ru');
  });

  test('keyboard: Enter opens the menu, arrows move, Enter picks', async () => {
    render(<LanguageSelector />);
    const toggle = screen.getByRole('button', { name: 'Language: English, EN' });
    toggle.focus();
    userEvent.keyboard('{Enter}');
    await screen.findAllByRole('menuitemradio');
    userEvent.keyboard('{ArrowDown}');   // react-bootstrap moves focus into the menu
    userEvent.keyboard('{ArrowDown}');
    userEvent.keyboard('{ArrowDown}');
    expect(screen.getByRole('menuitemradio', { name: 'Español' })).toHaveFocus();
    await act(async () => { userEvent.keyboard('{Enter}'); });
    await waitFor(() => expect(document.documentElement.lang).toBe('es'));
  });

  test('the header shows it on the landing page and in the app', async () => {
    render(<App />);
    expect(await screen.findByRole('button', { name: 'Language: English, EN' })).toBeInTheDocument();
  });
});
