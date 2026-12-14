import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import App from '../../App';

const box = (el, top, height) => {
  Object.defineProperty(el, 'offsetTop', { configurable: true, value: top });
  Object.defineProperty(el, 'offsetHeight', { configurable: true, value: height });
};

beforeEach(() => {
  window.history.replaceState(null, '', '/');
  Element.prototype.scrollIntoView.mockClear();
});

describe('landing page scrolling (B-002)', () => {
  test('a header link scrolls once to the top of its section', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    // Daylight (the default here): solid band over the pale hero; Night: transparent over the dark photo (DS-25).
    expect(document.getElementById('header').className).not.toMatch(/header-transparent/);
    const nav = within(screen.getByRole('navigation', { name: 'Main' }));
    fireEvent.click(nav.getByText('About'));
    const calls = Element.prototype.scrollIntoView.mock.calls;
    expect(calls).toHaveLength(1);
    expect(calls[0][0]).toEqual({ behavior: 'smooth', block: 'start' });
    expect(Element.prototype.scrollIntoView.mock.instances[0].id).toBe('about');
    expect(nav.getByText('About').closest('[aria-current]')).toHaveAttribute('aria-current', 'page');
  });

  test('scrolling by hand only moves the highlight; the page is never scrolled for the user', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    box(document.getElementById('main'), 0, 800);
    box(document.getElementById('about'), 800, 600);
    box(document.getElementById('contact'), 1400, 600);
    Element.prototype.scrollIntoView.mockClear();
    Object.defineProperty(window, 'scrollY', { configurable: true, value: 1000 });
    act(() => { window.dispatchEvent(new Event('scroll')); });
    const nav = within(screen.getByRole('navigation', { name: 'Main' }));
    expect(nav.getByText('About').closest('[aria-current]')).toHaveAttribute('aria-current', 'page');
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled();
    Object.defineProperty(window, 'scrollY', { configurable: true, value: 0 });
  });

  test.each([['/help', 'about'], ['/accessibility', 'contact'], ['/no-such-page', 'about']])(
    'from %s the header link goes back to the landing page and its %s section (B-035)', async (path, section) => {
      window.history.replaceState(null, '', path);
      render(<App />);
      const nav = within(await screen.findByRole('navigation', { name: 'Main' }));
      Element.prototype.scrollIntoView.mockClear();
      fireEvent.click(nav.getByText(section === 'about' ? 'About' : 'Contact'));
      expect(window.location.pathname).toBe('/');
      await screen.findByText('Welcome to CoreSync');
      await waitFor(() => expect(Element.prototype.scrollIntoView.mock.instances.map((el) => el.id)).toContain(section));
    });
});
