import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import PageHeader, { PageHeadingLevel } from '../../components/layout/PageHeader';

const wrap = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>);

describe('PageHeader (DS-15)', () => {
  test('title as h1, purpose line, back link and actions', () => {
    wrap(<PageHeader title="Values" purpose="What matters" back={{ to: '/app', label: 'Today' }}
      actions={<button type="button">Add</button>} />);
    expect(screen.getByRole('heading', { level: 1, name: 'Values' })).toBeInTheDocument();
    expect(screen.getByText('What matters')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Today' })).toHaveAttribute('href', '/app');
    expect(screen.getByRole('button', { name: 'Add' })).toBeInTheDocument();
  });

  test('drops to h2 under a dialog route', () => {
    wrap(<PageHeadingLevel.Provider value={2}><PageHeader title="Report" /></PageHeadingLevel.Provider>);
    expect(screen.getByRole('heading', { level: 2, name: 'Report' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { level: 1 })).toBeNull();
  });

  // Guard: every app page renders a PageHeader (Design-System §5.1).
  test.each([
    'canvas/TodayView.js', 'canvas/ValuesGrid.js', 'canvas/GoalTree.js', 'canvas/GoalDetail.js', 'canvas/MapView.js',
    'canvas/OnboardingWizard.js', 'report/ReportPage.js', 'report/ReviewPage.js', 'report/ReportHistory.js',
    'components/community/Community.js',
  ])('%s uses PageHeader', (file) => {
    expect(readFileSync(resolve(__dirname, '../../', file), 'utf8')).toMatch(/<PageHeader\b/);
  });
});
