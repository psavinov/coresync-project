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

describe('PageHeader alignment (B-096)', () => {
  test('`centered` centres title, purpose and actions; the default stays start-aligned with actions on the right', () => {
    const { container, rerender } = wrap(<PageHeader centered title="Today" purpose="Due today" />);
    expect(container.querySelector('header').className).toMatch(/centered/);
    rerender(<MemoryRouter><PageHeader title="Report" /></MemoryRouter>);
    expect(container.querySelector('header').className).not.toMatch(/centered/);
    const css = readFileSync(resolve(__dirname, '../../components/layout/PageHeader.module.css'), 'utf8');
    const rule = (selector) => css.match(new RegExp(`${selector.replace(/\./g, '\\.')} \\{([^}]*)\\}`))[1];
    expect(rule('.header')).toMatch(/text-align: start/);
    expect(rule('.centered')).toMatch(/text-align: center/);
    expect(rule('.centered .row')).toMatch(/align-items: center/);
    expect(rule('.centered .actions')).toMatch(/justify-content: center/);
  });

  test.each([
    ['canvas/TodayView.js', true], ['canvas/ValuesGrid.js', true], ['components/community/Community.js', true],
    ['report/ReportPage.js', false], ['canvas/GoalDetail.js', false], ['report/ReportHistory.js', false],
  ])('%s centred: %s', (file, centred) => {
    const source = readFileSync(resolve(__dirname, '../../', file), 'utf8');
    expect(/<PageHeader centered\b/.test(source)).toBe(centred);
  });
});
