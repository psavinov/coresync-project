import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ReportHistory, { historyPoints } from '../../report/ReportHistory';
import { useAuth } from '../../context/AuthContext';
import { PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');

// newest first, as the API lists them
const SNAPS = [
  { id: 'r3', created_at: '2026-11-22T08:00:00', alignment: 72, follow_through: 0.8, values: ['v1', 'v2'], goals_achieved: ['g1', 'g2'],
    by_value: { v1: { importance: 0.5, effort: 0.4 } } },
  { id: 'r2', created_at: '2026-11-15T08:00:00', alignment: 64, follow_through: null, values: ['v1'], goals_achieved: ['g1'],
    by_value: { v1: { importance: 0.6, effort: 0.3 } } },
  { id: 'r1', created_at: '2026-11-08T08:00:00', alignment: 60, follow_through: 0.5, values: ['v1'], goals_achieved: [],
    by_value: {} },
];
const VALUES = [VALUE];

function renderHistory(snaps = SNAPS) {
  reportApi.listReportSnapshotsAPICall.mockImplementation((u, limit, tk, ok) => ok(snaps));
  return render(<MemoryRouter><ReportHistory values={VALUES} /></MemoryRouter>);
}

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('ReportHistory (I-02.18)', () => {
  test('points are oldest first with markers for goals achieved and values added since the previous report', () => {
    const points = historyPoints(SNAPS);
    expect(points.map((p) => [p.id, p.first, p.second, p.achieved, p.added])).toEqual([
      ['r1', 60, 50, 0, 0], ['r2', 64, null, 1, 0], ['r3', 72, 80, 1, 1],
    ]);
    expect(historyPoints(SNAPS, 'v1').map((p) => [p.first, p.second])).toEqual([[null, null], [60, 30], [50, 40]]);
  });

  test('chart with legend, end labels, caption and the numbers as a table', () => {
    renderHistory();
    expect(reportApi.listReportSnapshotsAPICall).toHaveBeenCalledWith('u1', 52, PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.getByRole('img', { name: /Alignment and Follow-through over 3 saved reports/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Back to the report' })).toHaveAttribute('href', '/app/report');
    const rows = within(screen.getByRole('table')).getAllByRole('row').map((r) => r.textContent);
    expect(rows[1]).toMatch(/7280%1 goal achieved, 1 value added$/);
    expect(rows[2]).toMatch(/64–1 goal achieved$/);
    expect(document.querySelectorAll('svg path[d^="M"]').length).toBeGreaterThanOrEqual(2);
  });

  test('hover shows a tooltip for the nearest report', () => {
    renderHistory();
    const svg = screen.getByRole('img', { name: /saved reports/ });
    svg.getBoundingClientRect = () => ({ left: 0, width: 640, top: 0, height: 240 });
    fireEvent.mouseMove(svg, { clientX: 600 });
    expect(screen.getByText('Alignment: 72')).toBeInTheDocument();
    expect(screen.getByText('Follow-through: 80%')).toBeInTheDocument();
    fireEvent.mouseLeave(svg);
    expect(screen.queryByText('Alignment: 72')).toBeNull();
  });

  test('the value toggle switches to importance vs. effort share', () => {
    renderHistory();
    userEvent.selectOptions(screen.getByLabelText('Show'), 'v1');
    expect(screen.getByText('Family: share of importance vs. share of effort (%) for each saved report.')).toBeInTheDocument();
    expect(within(screen.getByRole('table')).getAllByRole('columnheader').map((h) => h.textContent))
      .toEqual(['Date', 'Importance share', 'Effort share', 'Events']);
  });

  test('fewer than two reports explains when history appears', () => {
    renderHistory([SNAPS[0]]);
    expect(screen.getByText(/Your history appears after two saved reports/)).toBeInTheDocument();
  });

  test('no axe violations', async () => {
    const { container } = renderHistory();
    expect(await axeViolations(container)).toEqual([]);
  });
});
