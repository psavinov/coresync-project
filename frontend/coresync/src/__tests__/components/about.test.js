import { render, screen, within } from '@testing-library/react';
import App from '../../App';
import { ABOUT_STEPS } from '../../components/About';

beforeEach(() => {
  window.history.replaceState(null, '', '/');
});

describe('landing About section (B-046)', () => {
  test('a clear pitch and the product in four ordered steps: values, goals, actions, report', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    const section = within(document.getElementById('about'));
    expect(section.getByRole('heading', { level: 2, name: 'Live by what matters most' })).toBeInTheDocument();
    expect(section.getByText(/CoreSync is a goal app that starts with your values/)).toBeInTheDocument();
    expect(ABOUT_STEPS.map((s) => s.key)).toEqual(['values', 'goals', 'actions', 'report']);
    const steps = section.getAllByRole('listitem');
    expect(steps).toHaveLength(4);
    expect(within(steps[0]).getByRole('heading', { level: 3 })).toHaveTextContent('1. Name your values');
    expect(within(steps[3]).getByRole('heading', { level: 3 })).toHaveTextContent('4. See where your effort goes');
    expect(section.queryByText('What it is all about')).toBeNull();
  });
});
