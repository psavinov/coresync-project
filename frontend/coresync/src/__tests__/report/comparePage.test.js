import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ComparePage, changeChips, valueRows } from '../../report/Compare';
import { useAuth } from '../../context/AuthContext';
import { GOAL, PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';
import { trackEvent } from '../../analytics/client';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../analytics/client', () => ({ trackEvent: vi.fn() }));

const SNAPS = [
  { id: 'r3', created_at: '2026-11-22T08:00:00', trigger: 'weekly', alignment: 72 },
  { id: 'r2', created_at: '2026-11-15T08:00:00', trigger: 'weekly', alignment: 64 },
  { id: 'r1', created_at: '2026-11-08T08:00:00', trigger: 'manual', alignment: 60 },
];
const DIFF = {
  a: { id: 'r2', created_at: '2026-11-15T08:00:00' }, b: { id: 'r3', created_at: '2026-11-22T08:00:00' }, same_algorithm: true,
  values_added: [{ id: 'v9', title: 'Art' }], values_removed: [{ id: 'v8', title: 'Chess' }],
  goals_added: ['g2', 'gx'], goals_removed: ['g7'], goals_achieved: ['g4'], goals_with_new_targets: ['g1'],
  goal_titles: { g2: 'Run 5k (as saved)', g7: 'Old goal', g4: null },
  status_changes: [],
  by_value: {
    v1: { title: 'Health', importance: 0.1, effort: 0.2, points: { from: 20, to: 12, delta: -8 }, weight: { from: 4, to: 5 }, events: {}, before: { importance: 0.4, effort: 0.1, status: 'needs_attention' },
      after: { importance: 0.5, effort: 0.3, status: 'aligned' } },
    v9: { title: 'Art', importance: null, effort: null, before: null, after: { importance: 0.2, effort: 0.25, status: 'aligned' } },
    v8: { title: 'Chess', importance: null, effort: null, before: { importance: 0.3, effort: 0.5, status: 'over_invested' }, after: null },
  },
  alignment: { from: 64, to: 72, delta: 8 }, follow_through: { from: 0.5, to: 0.4, delta: -0.1 }, check_ins_done: {},
};
const GOALS = [{ ...GOAL, _id: 'g4', title: 'Learn guitar' }, { ...GOAL, _id: 'g1', title: 'Weekly dinner' }];

function renderCompare({ path = '/app/report/compare', snaps = SNAPS } = {}) {
  reportApi.listReportSnapshotsAPICall.mockImplementation((u, limit, tk, ok) => ok(snaps));
  reportApi.compareReportsAPICall.mockImplementation((u, a, b, tk, ok) => ok({ ...DIFF, a: { ...DIFF.a, id: a }, b: { ...DIFF.b, id: b } }));
  reportApi.explainScoreAPICall.mockImplementation((u, a, b, tk, ok) => ok({ reasons: [{ code: 'GOALS_ADDED', params: { count: 2 } }] }));
  return render(<MemoryRouter initialEntries={[path]}><ComparePage goals={GOALS} /></MemoryRouter>);
}

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('ComparePage (I-02.19, RP-01)', () => {
  test('defaults to the latest two, shows before → after headlines, one row per value and named changes', async () => {
    renderCompare();
    await waitFor(() => expect(reportApi.compareReportsAPICall).toHaveBeenCalledWith('u1', 'r2', 'r3', PROFILE.token, expect.any(Function), expect.any(Function)));
    expect(trackEvent).toHaveBeenCalledWith('report_compare_opened', {});
    expect(screen.getByLabelText('From')).toHaveValue('r2');
    expect(screen.getByLabelText('To')).toHaveValue('r3');
    expect(screen.getByText('64 → 72')).toBeInTheDocument();
    expect(screen.getByText('Up 8')).toBeInTheDocument();
    expect(screen.getByText('Down 10%')).toBeInTheDocument();
    expect(screen.getByText('64 → 72 (+8)')).toBeInTheDocument();                 // RP-02 waterfall
    expect(screen.getByText('importance 4 → 5')).toBeInTheDocument();
    const values = screen.getByRole('region', { name: 'Value by value' });
    const rows = within(values).getAllByRole('listitem');
    expect(rows.map((r) => within(r).getByRole('heading').textContent)).toEqual(['Health', 'Art', 'Chess']);
    expect(rows[0]).toHaveTextContent('Needs attention → Aligned');
    expect(rows[0]).toHaveTextContent('40% → 50%');
    expect(rows[1]).toHaveTextContent('New value');
    expect(rows[1]).toHaveTextContent('– → 20%');
    expect(rows[2]).toHaveTextContent('Value removed');
    const changes = screen.getByRole('region', { name: 'What changed' });
    expect(within(changes).getByText('Achieved: Learn guitar')).toBeInTheDocument();          // live name when the snapshot has none
    expect(within(changes).getByText('Added: Run 5k (as saved)')).toBeInTheDocument();       // the stored name wins
    expect(within(changes).getByText('Added: A goal that no longer exists')).toBeInTheDocument();
    expect(within(changes).getByText('Removed: Old goal')).toBeInTheDocument();
    expect(within(changes).getByText('Targets added: Weekly dinner')).toBeInTheDocument();
    expect(within(changes).getByText('You added 2 goals.')).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: /Open the report from/ }).map((a) => a.getAttribute('href')))
      .toEqual(['/app/report/r2', '/app/report/r3']);
  });

  test('the pair stays in the URL; the same report twice asks for two; a vanished report says so', async () => {
    renderCompare({ path: '/app/report/compare?a=r1&b=r3' });
    await waitFor(() => expect(reportApi.compareReportsAPICall).toHaveBeenCalledWith('u1', 'r1', 'r3', PROFILE.token, expect.any(Function), expect.any(Function)));
    userEvent.selectOptions(screen.getByLabelText('From'), 'r3');
    expect(await screen.findByText('Choose two different reports.')).toBeInTheDocument();
    reportApi.compareReportsAPICall.mockImplementation((u, a, b, tk, ok, err) => err({ status: 404 }));
    userEvent.selectOptions(screen.getByLabelText('From'), 'r2');
    expect(await screen.findByRole('alert')).toHaveTextContent('This report is no longer available.');
  });

  test('fewer than two reports explains why; the plan gate shows an upgrade prompt and loads nothing', () => {
    const { unmount } = renderCompare({ snaps: [SNAPS[0]] });
    expect(screen.getByText(/You need at least two saved reports/)).toBeInTheDocument();
    unmount();
    vi.clearAllMocks();
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'reports.compare': false } } });
    renderCompare();
    expect(screen.getByRole('note')).toHaveTextContent('Comparing reports: not included in your plan.');
    expect(reportApi.listReportSnapshotsAPICall).not.toHaveBeenCalled();
    expect(reportApi.compareReportsAPICall).not.toHaveBeenCalled();
  });

  test('helpers: rows by importance now, scale is the largest share; chips fall back to live names', () => {
    const { rows, scale } = valueRows(DIFF.by_value);
    expect(rows.map((r) => r.id)).toEqual(['v1', 'v9', 'v8']);
    expect(scale).toBe(0.5);
    expect(valueRows({}).scale).toBe(0.1);
    const t = (k, p) => `${k}:${p?.title}`;
    expect(changeChips(t, { ...DIFF, goal_titles: undefined }, GOALS).map((c) => c.text)[0]).toBe('compare.chip_achieved:Learn guitar');
  });

  test('no axe violations', async () => {
    const { container } = renderCompare();
    await screen.findByText('64 → 72');
    expect(await axeViolations(container)).toEqual([]);
  });
});
