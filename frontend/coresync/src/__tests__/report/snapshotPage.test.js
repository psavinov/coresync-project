import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import SnapshotPage, { asReport, snapshotItems } from '../../report/SnapshotPage';
import { useAuth } from '../../context/AuthContext';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';
import * as aiApi from '../../util/api/ai.api';
import { trackEvent } from '../../analytics/client';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../util/api/ai.api');
vi.mock('../../analytics/client', () => ({ trackEvent: vi.fn() }));

const insight = (code, entityIds, params = {}) => ({ code, severity: 2, entity_ids: entityIds, params, priority: 5 });
const SNAPSHOT = {
  _id: 'r2', created_at: '2026-12-06T18:00:00', trigger: 'weekly', algorithm_version: '2.0',
  period: { from: '2026-11-09', to: '2026-12-06' }, rules: { STALE_AFTER_DAYS: 30 },
  metrics: {
    alignment: 64, follow_through: 0.5, effort_basis: 'blend',
    follow_through_counts: { done: 6, expected: 12, from: '2026-11-09', to: '2026-12-06' },
    by_value: { v1: { importance: 0.6, effort: 0.2, status: 'needs_attention' }, v2: { importance: 0.4, effort: 0.8, status: 'over_invested' } },
  },
  insights: {
    problems: [insight('GOALS_OVERDUE', ['g1', 'g2'], { count: 2 })],
    top: [insight('GOALS_OVERDUE', ['g1', 'g2'], { count: 2 })],
    wins: [insight('WINS', ['g3'], { count: 1, days: 30 })],
  },
  values: [{ _id: 'v1', title: 'Health (then)', weight: 5 }, { _id: 'v2', title: null, weight: 2 }],
  goals: [{ _id: 'g1', title: 'Run 5k (then)', value_id: 'v1' }, { _id: 'g2', title: null, value_id: 'v1' },
    { _id: 'g3', title: 'Read 10 books', value_id: 'v2', achieved: true }],
  previous: { id: 'r1', created_at: '2026-11-29T18:00:00', trigger: 'weekly', alignment: 60 },
  next: { id: 'r3', created_at: '2026-12-13T18:00:00', trigger: 'review', alignment: 70 },
  ai_summary: { output: { went_well: 'Good week.', suggestion: 'Rest.' }, label: 'AI suggestion' },
};
const VALUES = [{ ...VALUE, _id: 'v1', title: 'Health', color: '#00aa00' }, { ...VALUE, _id: 'v2', title: 'Family' }];
const GOALS = [{ ...GOAL, _id: 'g1', title: 'Run a marathon' }];   // g1 renamed since, g2 and g3 deleted

function renderSnapshot({ snapshot = SNAPSHOT, fail = false, state } = {}) {
  reportApi.getReportSnapshotAPICall.mockImplementation((u, id, tk, ok, err) => (fail ? err({ status: 404 }) : ok(snapshot)));
  return render(
    <MemoryRouter initialEntries={[{ pathname: '/app/report/r2', state }]}>
      <SnapshotPage reportId="r2" values={VALUES} goals={GOALS} />
    </MemoryRouter>,
  );
}

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('SnapshotPage (RP-01)', () => {
  test('shows the saved report read-only, with its stored names, paging and a way back to today', () => {
    renderSnapshot({ state: { from: 'history' } });
    expect(reportApi.getReportSnapshotAPICall).toHaveBeenCalledWith('u1', 'r2', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(trackEvent).toHaveBeenCalledWith('report_snapshot_opened', { source: 'history' });
    const banner = screen.getByRole('navigation', { name: 'Saved reports' });
    expect(banner).toHaveTextContent(/Saved report from .*\(weekly\)/);
    expect(within(banner).getByRole('link', { name: /Previous report/ })).toHaveAttribute('href', '/app/report/r1');
    expect(within(banner).getByRole('link', { name: /Next report/ })).toHaveAttribute('href', '/app/report/r3');
    expect(within(banner).getByRole('link', { name: 'Compare with the previous one' })).toHaveAttribute('href', '/app/report/compare?a=r1&b=r2');
    expect(within(banner).getByRole('link', { name: "Today's report" })).toHaveAttribute('href', '/app/report');
    // the snapshot's numbers, trend against the previous snapshot, no "why it changed"
    expect(screen.getByLabelText('64 out of 100')).toBeInTheDocument();
    expect(screen.getByText(/Up 4 since/)).toBeInTheDocument();
    expect(screen.getByText('6 of 12 done')).toBeInTheDocument();
    expect(reportApi.explainScoreAPICall).not.toHaveBeenCalled();
    // names as stored, live fallback, then "no longer exists" without a link
    expect(screen.getByRole('heading', { name: 'Health (then)' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Family' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Run 5k (then)' })).toHaveAttribute('href', '/app/goals/g1');
    expect(screen.getByText(/A goal that no longer exists/)).toBeInTheDocument();
    expect(screen.getByText('Read 10 books')).not.toHaveAttribute('href');
    // read-only: no Fix / Hide / Achieve / CTA buttons
    expect(screen.queryByRole('button', { name: /Hide/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /achieved/i })).toBeNull();
    expect(screen.queryByRole('link', { name: /Update deadline/ })).toBeNull();
    expect(screen.queryByRole('link', { name: /Plan an action/ })).toBeNull();
    expect(screen.queryByText(/Streak|streak/)).toBeNull();
    expect(aiApi.getWeeklyAiSummaryAPICall).not.toHaveBeenCalled();
  });

  test('the stored AI recap shows only to users who opted in', () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true } });
    const { unmount } = renderSnapshot();
    expect(screen.getByText('Good week.')).toBeInTheDocument();
    unmount();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: false } });
    renderSnapshot();
    expect(screen.queryByText('Good week.')).toBeNull();
  });

  test('an older algorithm says the rules changed; the first report has no Previous or compare link', () => {
    renderSnapshot({ snapshot: { ...SNAPSHOT, algorithm_version: '1.0', previous: null } });
    expect(screen.getByText(/earlier version of the rules \(1\.0\)/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Previous report/ })).toBeNull();
    expect(screen.queryByRole('link', { name: 'Compare with the previous one' })).toBeNull();
    expect(trackEvent).toHaveBeenCalledWith('report_snapshot_opened', { source: 'link' });
  });

  test('a report that is gone (retention, deleted, not yours) gets a friendly state with a way to history', () => {
    renderSnapshot({ fail: true });
    expect(screen.getByText('This report is no longer available.')).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'History' }).some((a) => a.getAttribute('href') === '/app/report/history')).toBe(true);
  });

  test('without the compare entitlement there is no compare link', () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'reports.compare': false } } });
    renderSnapshot();
    expect(screen.queryByRole('link', { name: 'Compare with the previous one' })).toBeNull();
  });

  test('helpers', () => {
    const items = snapshotItems(SNAPSHOT, VALUES, GOALS, 'gone');
    expect(items.values.map((v) => [v.title, v.color])).toEqual([['Health (then)', '#00aa00'], ['Family', VALUE.color]]);
    expect(items.goals.map((g) => [g.title, g.gone])).toEqual([['Run 5k (then)', false], ['gone', true], ['Read 10 books', true]]);
    expect(asReport(SNAPSHOT).inputs_summary.follow_through.done).toBe(6);
    expect(asReport({}).insights.top).toEqual([]);
  });

  test('no axe violations', async () => {
    const { container } = renderSnapshot();
    expect(await axeViolations(container)).toEqual([]);
  });
});
