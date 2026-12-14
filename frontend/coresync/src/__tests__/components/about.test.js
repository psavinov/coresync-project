import { render, screen, within } from '@testing-library/react';
import App from '../../App';
import { ABOUT_STEPS } from '../../components/About';

beforeEach(() => {
  window.history.replaceState(null, '', '/');
});

describe('landing About section (B-046)', () => {
  test('a clear pitch, how it works in three steps (DS-17), then the report', async () => {
    render(<App />);
    await screen.findByText('Welcome to CoreSync');
    const section = within(document.getElementById('about'));
    expect(section.getByRole('heading', { level: 2, name: 'Live by what matters most' })).toBeInTheDocument();
    expect(section.getByText(/CoreSync is a goal app that starts with your values/)).toBeInTheDocument();
    expect(ABOUT_STEPS.map((s) => s.key)).toEqual(['values', 'goals', 'actions']);
    const steps = section.getAllByRole('listitem');
    expect(steps).toHaveLength(3);
    expect(within(steps[0]).getByRole('heading', { level: 3 })).toHaveTextContent('1. Name your values');
    expect(within(steps[2]).getByRole('heading', { level: 3 })).toHaveTextContent('3. Act a little every day');
    expect(section.getByText('See where your effort goes.')).toBeInTheDocument();
    expect(section.queryByText('What it is all about')).toBeNull();
  });
});
