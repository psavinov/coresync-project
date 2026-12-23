import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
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
  return render(
    <MemoryRouter initialEntries={['/app/report/history']}>
      <Routes>
        <Route path="/app/report/history" element={<ReportHistory values={VALUES} />} />
        <Route path="/app/report/:id" element={<p>Opened saved report</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

// jsdom has no PointerEvent: a MouseEvent with a pointerType is enough for the chart
if (!window.PointerEvent) {
  window.PointerEvent = class PointerEvent extends MouseEvent {
    constructor(type, init = {}) { super(type, init); this.pointerType = init.pointerType || 'mouse'; }
  };
}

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
    expect(screen.getByRole('slider', { name: /Alignment and Follow-through over 3 saved reports/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Back to the report' })).toHaveAttribute('href', '/app/report');
    const rows = within(screen.getByRole('table')).getAllByRole('row').map((r) => r.textContent);
    expect(rows[1]).toMatch(/7280%1 goal achieved, 1 value addedCompare with the one before$/);
    expect(rows[2]).toMatch(/64–1 goal achievedCompare with the one before$/);
    expect(rows[3]).toMatch(/6050%$/);                                         // the oldest has nothing to compare with
    expect(document.querySelectorAll('svg path[d^="M"]').length).toBeGreaterThanOrEqual(2);
  });

  test('hover or tap shows a tooltip for the nearest report and a button to open it (RP-01)', () => {
    const { container } = renderHistory();
    const svg = container.querySelector('svg[viewBox="0 0 640 240"]');
    svg.getBoundingClientRect = () => ({ left: 0, width: 640, top: 0, height: 240 });
    fireEvent.pointerMove(svg, { clientX: 600, pointerType: 'mouse' });
    expect(screen.getByText('Alignment: 72')).toBeInTheDocument();
    expect(screen.getByText('Follow-through: 80%')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Open the report from/ })).toHaveAttribute('href', '/app/report/r3');
    fireEvent.pointerLeave(svg, { pointerType: 'mouse' });
    expect(screen.queryByText('Alignment: 72')).toBeNull();
    fireEvent.pointerDown(svg, { clientX: 40, pointerType: 'touch' });          // a tap stays after the finger lifts
    fireEvent.pointerLeave(svg, { pointerType: 'touch' });
    expect(screen.getByText('Alignment: 60')).toBeInTheDocument();
  });

  test('keyboard: arrows move between reports, Enter opens the one in focus (RP-01)', () => {
    renderHistory();
    const slider = screen.getByRole('slider');
    expect(slider).toHaveAttribute('aria-valuenow', '3');
    fireEvent.keyDown(slider, { key: 'ArrowLeft' });                           // starts on the newest
    expect(slider).toHaveAttribute('aria-valuenow', '3');
    fireEvent.keyDown(slider, { key: 'ArrowLeft' });
    expect(slider).toHaveAttribute('aria-valuenow', '2');
    expect(slider.getAttribute('aria-valuetext')).toMatch(/Alignment 64, Follow-through –/);
    fireEvent.keyDown(slider, { key: 'Home' });
    fireEvent.keyDown(slider, { key: 'ArrowLeft' });
    expect(slider).toHaveAttribute('aria-valuenow', '1');
    fireEvent.keyDown(slider, { key: 'Enter' });
    expect(screen.getByText('Opened saved report')).toBeInTheDocument();
  });

  test('Home goes to the oldest report, also as the first key; same-second reports keep their order (B-125)', () => {
    renderHistory();
    fireEvent.keyDown(screen.getByRole('slider'), { key: 'Home' });
    expect(screen.getByRole('slider')).toHaveAttribute('aria-valuenow', '1');
    const twin = (id) => ({ ...SNAPS[0], id, created_at: '2026-12-23 10:00:00' });
    expect(historyPoints([twin('newer'), twin('older')]).map((p) => p.id)).toEqual(['older', 'newer']);
  });

  test('table rows open the saved report and compare it with the one before (RP-01)', () => {
    renderHistory();
    const table = screen.getByRole('table');
    const dates = within(table).getAllByRole('link').map((a) => a.getAttribute('href'));
    expect(dates).toEqual(['/app/report/r3', '/app/report/compare?a=r2&b=r3', '/app/report/r2',
      '/app/report/compare?a=r1&b=r2', '/app/report/r1']);
  });

  test('the value toggle switches to importance vs. effort share', () => {
    renderHistory();
    userEvent.selectOptions(screen.getByLabelText('Show'), 'v1');
    expect(screen.getByText('Family: share of importance vs. share of effort (%) for each saved report.')).toBeInTheDocument();
    expect(within(screen.getByRole('table')).getAllByRole('columnheader').map((h) => h.textContent))
      .toEqual(['Date', 'Importance share', 'Effort share', 'Events', 'Compare reports']);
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
