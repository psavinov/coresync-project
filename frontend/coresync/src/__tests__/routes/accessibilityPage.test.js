import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from '../../App';
import Footer from '../../components/Footer';
import { documentTitle, routeKey } from '../../routes/routeTitles';
import { axeViolations } from '../../test-utils/axe';

const visit = (path) => window.history.replaceState(null, '', path);

describe('/accessibility (I-04.23)', () => {
  test('a public, titled statement with a feedback contact', async () => {
    visit('/accessibility');
    const { container } = render(<App />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Accessibility statement' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Email accessibility@coresync.me' })).toHaveAttribute('href', 'mailto:accessibility@coresync.me');
    expect(screen.getByText(/WCAG\) 2\.2 at level AA/)).toBeInTheDocument();
    expect(routeKey('/accessibility')).toBe('accessibility');
    expect(documentTitle('/accessibility')).toBe('Accessibility – CoreSync');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('linked from the footer on public pages, no footer inside the app', async () => {
    visit('/');
    const { unmount } = render(<App />);
    const footer = await screen.findByRole('navigation', { name: 'Footer' });
    expect(within(footer).getByRole('link', { name: 'Accessibility' })).toHaveAttribute('href', '/accessibility');
    expect(within(footer).getByRole('link', { name: 'Security' })).toHaveAttribute('href', '/security.html');
    unmount();
    for (const path of ['/app/values', '/settings/account']) {
      const view = render(<MemoryRouter initialEntries={[path]}><Footer /></MemoryRouter>);
      expect(view.container).toBeEmptyDOMElement();
      view.unmount();
    }
  });
});
