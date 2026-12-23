import { fireEvent, render, screen, within } from '@testing-library/react';
import App from '../../App';
import { formatPrice, PLAN_PRICES } from '../../components/Pricing';

beforeEach(() => {
  window.history.replaceState(null, '', '/');
  Element.prototype.scrollIntoView.mockClear();
});

describe('landing Pricing section (B-045)', () => {
  test('prices match the deck: Free $0, Premium $7.99 a month', () => {
    expect(PLAN_PRICES).toEqual({ free: 0, premium: 7.99 });
    expect(formatPrice(0, 'en')).toBe('$0');
    expect(formatPrice(7.99, 'en')).toBe('$7.99');
  });

  test('two plan cards (I-07.15) with price and what you get, placed between About and Contact', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    const section = document.getElementById('pricing');
    expect(section).not.toBeNull();
    const ids = [...document.querySelectorAll('section[id]')].map((el) => el.id);
    expect(ids.indexOf('pricing')).toBe(ids.indexOf('about') + 1);
    expect(ids.indexOf('contact')).toBe(ids.indexOf('pricing') + 1);
    const premium = within(screen.getByTestId('plan-premium'));
    expect(premium.getByRole('heading', { name: 'Premium' })).toBeInTheDocument();
    expect(premium.getByText('An automatic weekly report and report comparisons')).toBeInTheDocument();
    expect(within(screen.getByTestId('plan-premium')).getByText('$7.99')).toBeInTheDocument();
    expect(within(screen.getByTestId('plan-free')).getByText('$0')).toBeInTheDocument();
    expect(screen.getAllByText('/ month')).toHaveLength(2);
    expect(section).not.toHaveTextContent(/Advanced|Webhook/);
  });

  test('beta: paid plans are marked "Coming soon!" (billing off on the API), Free is not', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    expect(within(screen.getByTestId('plan-premium')).getByText('Coming soon!')).toBeInTheDocument();
    expect(within(screen.getByTestId('plan-free')).queryByText('Coming soon!')).toBeNull();
    expect(within(screen.getByTestId('plan-free')).getByText('Goal and action ideas, community and chat')).toBeInTheDocument();
    expect(within(screen.getByTestId('plan-premium')).getByText('AI coach: up to 30 drafts a day')).toBeInTheDocument();
  });

  test('the header has a Pricing link that scrolls to the section', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    const nav = within(screen.getByRole('navigation', { name: 'Main' }));
    const labels = nav.getAllByText(/^(About|Pricing|Contact)$/).map((el) => el.textContent);
    expect(labels).toEqual(['About', 'Pricing', 'Contact']);
    fireEvent.click(nav.getByText('Pricing'));
    expect(Element.prototype.scrollIntoView.mock.instances[0].id).toBe('pricing');
  });
});
