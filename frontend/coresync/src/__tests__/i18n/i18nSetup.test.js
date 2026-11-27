import { act, render, screen } from '@testing-library/react';
import { useTranslation } from 'react-i18next';
import i18n, { detectLanguage, LANG_KEY, loadNamespace, NAMESPACES, setLanguage } from '../../i18n';

const storage = (value) => ({ getItem: (key) => (key === LANG_KEY ? value : null) });

describe('language detection order (I-01.03)', () => {
  test('profile language wins over everything', () => {
    expect(detectLanguage({ profileLanguage: 'es', storage: storage('ru'), navigatorLanguages: ['en-US'] })).toBe('es');
  });

  test('then the stored choice on this device', () => {
    expect(detectLanguage({ storage: storage('ru'), navigatorLanguages: ['es-ES'] })).toBe('ru');
  });

  test('then the first supported browser language (region and case ignored)', () => {
    expect(detectLanguage({ storage: storage(null), navigatorLanguages: ['de-DE', 'ES-mx', 'ru'] })).toBe('es');
  });

  test('then English; unsupported values anywhere are skipped', () => {
    expect(detectLanguage({ profileLanguage: 'fr', storage: storage('xx'), navigatorLanguages: ['de', 'it'] })).toBe('en');
    expect(detectLanguage({ storage: null, navigatorLanguages: [] })).toBe('en');
  });

  test('a storage that throws (private mode) is ignored', () => {
    const broken = { getItem: () => { throw new Error('denied'); } };
    expect(detectLanguage({ storage: broken, navigatorLanguages: ['ru-RU'] })).toBe('ru');
  });
});

function Today() {
  const { t } = useTranslation();
  return <p>{t('nav.today')}</p>;
}

describe('switching language (I-01.03)', () => {
  test('changeLanguage re-renders without a reload and sets <html lang>', async () => {
    i18n.addResourceBundle('ru', 'common', { nav: { today: 'Сегодня' } }, true, true);
    render(<Today />);
    expect(screen.getByText('Today')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('en');
    await act(async () => { await i18n.changeLanguage('ru'); });
    expect(screen.getByText('Сегодня')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('ru');
  });

  test('setLanguage remembers the choice; unknown codes fall back to English', async () => {
    await act(async () => { await setLanguage('es-AR'); });
    expect(localStorage.getItem(LANG_KEY)).toBe('es');
    expect(i18n.language).toBe('es');
    await act(async () => { await setLanguage('klingon'); });
    expect(localStorage.getItem(LANG_KEY)).toBe('en');
  });

  test('a string missing in a language falls back to English', async () => {
    i18n.addResource('en', 'common', 'test_only_key', 'Only in English');
    await act(async () => { await i18n.changeLanguage('es'); });
    expect(i18n.t('nav.values')).toBe('Valores');                    // translated
    expect(i18n.t('test_only_key')).toBe('Only in English');         // missing in es → English
  });
});

describe('lazy namespaces (I-01.03)', () => {
  test('each language/namespace file loads on demand; a missing translation file resolves empty', async () => {
    for (const ns of NAMESPACES) {
      const bundle = await loadNamespace('en', ns);
      expect(Object.keys(bundle).length).toBeGreaterThan(0);
    }
    expect(Object.keys(await loadNamespace('ru', 'canvas')).length).toBeGreaterThan(0);
    expect(await loadNamespace('de', 'canvas')).toEqual({});          // no such translation file
  });
});
