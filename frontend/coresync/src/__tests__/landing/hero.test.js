import { vi } from 'vitest';
import { act, fireEvent, render } from '@testing-library/react';
import Hero from '../../landing/Hero';
import { ThemeProvider } from '../../theme/ThemeContext';
import { SESSION_KEY } from '../../landing/heroPicker';

const renderHero = () => render(<ThemeProvider><Hero /></ThemeProvider>);

beforeEach(() => {
  window.sessionStorage.setItem(SESSION_KEY, '1');
  window.localStorage.removeItem('coresync.theme');
});

describe('<Hero> (DS-25)', () => {
  test('renders one decorative picture for the session index, AVIF and WebP per size, with the focal point', () => {
    const { container } = renderHero();
    const pictures = container.querySelectorAll('picture');
    expect(pictures).toHaveLength(1);
    expect(pictures[0].dataset.heroId).toBe('L2');
    expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
    const srcsets = [...pictures[0].querySelectorAll('source')].map((s) => [s.getAttribute('media'), s.getAttribute('srcset')]);
    expect(srcsets).toEqual([
      ['(max-width: 767px)', '/img/hero/L2-sm.avif'], ['(max-width: 767px)', '/img/hero/L2-sm.webp'],
      ['(max-width: 1280px)', '/img/hero/L2-md.avif'], ['(max-width: 1280px)', '/img/hero/L2-md.webp'],
      [null, '/img/hero/L2-lg.avif'], [null, '/img/hero/L2-lg.webp'],
    ]);
    const img = pictures[0].querySelector('img');
    expect(img).toHaveAttribute('alt', '');
    expect(img).toHaveAttribute('fetchpriority', 'high');
    expect(img.style.objectPosition).toMatch(/%/);
    expect(container.firstChild.style.getPropertyValue('--hero-scrim')).toMatch(/^rgba\(246, 247, 249, 0\.\d+\)$/);
  });

  test('a theme switch keeps the index: the paired Night image fades in over the old one, which is then dropped', () => {
    vi.useFakeTimers();
    try {
      const { container } = renderHero();
      fireEvent.load(container.querySelector('img'));
      act(() => { window.dispatchEvent(new StorageEvent('storage', { key: 'coresync.theme', newValue: 'dark' })); });
      let ids = [...container.querySelectorAll('picture')].map((p) => p.dataset.heroId);
      expect(ids).toEqual(['L2', 'D5']);                          // old layer stays visible until the pair has loaded
      expect(container.firstChild.style.getPropertyValue('--hero-scrim')).toMatch(/^rgba\(11, 17, 28, /);
      fireEvent.load(container.querySelectorAll('img')[1]);
      act(() => { vi.advanceTimersByTime(500); });
      ids = [...container.querySelectorAll('picture')].map((p) => p.dataset.heroId);
      expect(ids).toEqual(['D5']);
    } finally {
      vi.useRealTimers();
    }
  });
});
