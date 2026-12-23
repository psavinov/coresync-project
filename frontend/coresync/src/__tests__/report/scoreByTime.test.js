import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import HowCalculated from '../../report/HowCalculated';
import ReportHistory, { historyPoints } from '../../report/ReportHistory';
import { SummaryCard, trendOf } from '../../report/ReportPage';
import { useAuth } from '../../context/AuthContext';
import * as reportApi from '../../util/api/report.api';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: {}, flags: {}, upgrades: {} } }));

const VALUES = [{ _id: 'v1', title: 'Health', weight: 3 }];
const report = (version, rules) => ({
  algorithm_version: version,
  metrics: { alignment: 80, follow_through: 0.5, effort_basis: 'blend', by_value: { v1: { importance: 1, effort: 1, status: 'aligned',
    inputs: { weight: 3, total_weight: 3, planned: 90, planned_total: 900, done: 60, done_total: 120 } } } },
  insights: { problems: [], top: [], wins: [] }, inputs_summary: { follow_through: {}, rules },
});

describe('The score by time (I-02.26)', () => {
  test('explains minutes and the ¾ / ¼ split, with hours for each value', () => {
    render(<HowCalculated report={report('3.0', { PLANNED_WEIGHT: 0.25 })} values={VALUES} />);
    expect(screen.getByText(/Effort is time: 75% of it what you did in the last 30 days, 25% what is planned for the next 30/)).toBeInTheDocument();
    expect(screen.getByText(/counts as 30 minutes; one time counts as 4 hours at most/)).toBeInTheDocument();
    expect(screen.getByText(/planned 1.5 h of 15 h, done 1 h of 2 h/)).toBeInTheDocument();
  });

  test('a report saved with the earlier calculation keeps its own explanation', () => {
    render(<HowCalculated report={report('2.0', { PLANNED_WEIGHT: 0.5 })} values={VALUES} />);
    expect(screen.getByText(/Effort is half planned/)).toBeInTheDocument();
    expect(screen.getByText(/planned 90 of 900, done 60 of 120/)).toBeInTheDocument();
    expect(screen.queryByText(/hours at most/)).toBeNull();
  });

  test('no trend against a report of another calculation; the card says why', () => {
    const previous = { alignment: 60, created_at: '2026-12-01T08:00:00', algorithm_version: '2.0' };
    expect(trendOf(80, previous, '3.0')).toBeNull();
    expect(trendOf(80, { ...previous, algorithm_version: '3.0' }, '3.0')).toMatchObject({ key: 'up', delta: 20 });
    render(<MemoryRouter><SummaryCard report={report('3.0', {})} previous={previous} why={false} /></MemoryRouter>);
    expect(screen.getByText(/The calculation has changed since/)).toBeInTheDocument();
  });

  test('the history line breaks where the calculation changed', async () => {
    const list = ['2.0', '2.0', '3.0', '3.0'].map((version, i) => ({ id: `r${i}`, created_at: `2026-12-0${i + 1}T08:00:00`,
      algorithm_version: version, alignment: 50 + i, follow_through: 0.5 }));
    expect(historyPoints(list).map((p) => p.newRules)).toEqual([false, false, true, false]);
    reportApi.listReportSnapshotsAPICall.mockImplementation((u, n, t, ok) => ok(list));
    const { container } = render(<MemoryRouter><ReportHistory values={[]} /></MemoryRouter>);
    expect(await screen.findByText(/The line breaks where the calculation changed/)).toBeInTheDocument();
    const [score, follow] = [...container.querySelectorAll('figure svg[viewBox="0 0 640 240"] > path')].map((p) => p.getAttribute('d'));
    expect(score.match(/M/g)).toHaveLength(2);
    expect(follow.match(/M/g)).toHaveLength(1);
  });
});
