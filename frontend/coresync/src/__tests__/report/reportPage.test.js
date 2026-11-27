import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ReportPage, { insightCta, trendOf } from '../../report/ReportPage';
import { weeklyDoneByValue } from '../../report/ValueCards';
import * as logApi from '../../util/api/actionLog.api';
import { formatIsoDay } from '../../util/dates';
import { subDays } from 'date-fns';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../util/api/actionLog.api');

const TODAY = new Date();
const day = (ago) => formatIsoDay(subDays(TODAY, ago));
const VALUES = [
  { ...VALUE, _id: 'v1', title: 'Family', weight: 4 },
  { ...VALUE, _id: 'v2', title: 'Health', weight: 5, color: '#00aa00' },
  { ...VALUE, _id: 'v3', title: 'Fun', weight: 1 },
];

const insight = (code, entityIds, priority) => ({ code, severity: 2, entity_ids: entityIds, params: {}, priority });
const REPORT = {
  algorithm_version: 1,
  metrics: {
    alignment: 72, follow_through: 0.75,
    by_value: {
      v1: { importance: 0.4, effort: 0.6, status: 'over_invested' },
      v2: { importance: 0.5, effort: 0.2, status: 'needs_attention' },
      v3: { importance: 0.1, effort: 0.1, status: 'none' },
    },
  },
  inputs_summary: { follow_through: { done: 9, expected: 12 } },
  insights: {
    problems: [],
    top: [insight('GOALS_OVERDUE', ['g1'], 15), insight('VALUES_WITHOUT_GOALS', ['v2'], 8), insight('FOCUS', [], 4)],
    wins: [],
  },
};

function renderPage({ report = REPORT, snapshots = [{ id: 'r1', created_at: '2026-11-03T08:00:00', alignment: 64 }] } = {}) {
  reportApi.getReportV2APICall.mockImplementation((u, tk, ok) => ok(report));
  reportApi.listReportSnapshotsAPICall.mockImplementation((u, limit, tk, ok) => ok(snapshots));
  logApi.getActionLogsAPICall.mockImplementation((u, from, to, tk, ok) => ok([
    { value_id: 'v2', occurrence_date: day(0), status: 'done' },
    { value_id: 'v2', occurrence_date: day(1), status: 'done' },
    { value_id: 'v2', occurrence_date: day(8), status: 'skipped' },
    { value_id: 'v1', occurrence_date: day(50), status: 'done' },
  ]));
  return render(<MemoryRouter><FeedbackProvider><ReportPage values={VALUES} /></FeedbackProvider></MemoryRouter>);
}

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('ReportPage (I-02.09)', () => {
  test('summary card: score with trend, follow-through, h2/h3 hierarchy', () => {
    renderPage();
    expect(reportApi.listReportSnapshotsAPICall).toHaveBeenCalledWith('u1', 1, PROFILE.token, expect.any(Function), expect.any(Function));
    const summary = screen.getByRole('region', { name: 'Summary' });
    expect(within(summary).getByLabelText('72 out of 100')).toBeInTheDocument();
    expect(within(summary).getByText(/Up 8 since/)).toBeInTheDocument();
    expect(within(summary).getByText('75%')).toBeInTheDocument();
    expect(within(summary).getByText('9 of 12 done')).toBeInTheDocument();
    expect(within(summary).getAllByRole('heading', { level: 3 }).map((h) => h.textContent)).toEqual(['Alignment', 'Follow-through']);
  });

  test('without a snapshot, values or expected check-ins it says so', () => {
    renderPage({ report: { ...REPORT, metrics: { alignment: null, follow_through: null } }, snapshots: [] });
    expect(screen.getByText('Add a value to get your score.')).toBeInTheDocument();
    expect(screen.getByText('No check-ins were expected yet.')).toBeInTheDocument();
    expect(screen.getByText('Add a value to see how your effort compares.')).toBeInTheDocument();
  });

  test('top 3 next steps link to the fix', () => {
    renderPage();
    const steps = within(screen.getByRole('region', { name: 'Next steps' })).getAllByRole('listitem');
    expect(steps).toHaveLength(3);
    expect(within(steps[0]).getByText('Some goals are past their deadline.')).toBeInTheDocument();
    expect(within(steps[0]).getByRole('link', { name: 'Update deadline' })).toHaveAttribute('href', '/app/goals/g1');
    expect(within(steps[1]).getByRole('link', { name: 'Add a goal' })).toHaveAttribute('href', '/app/values/v2');
    expect(within(steps[2]).getByRole('link', { name: 'Review importance' })).toHaveAttribute('href', '/app/values');
  });

  test('"Hide for 30 days" dismisses the whole insight; Undo puts it back in order', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    reportApi.restoreInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    renderPage();
    userEvent.click(screen.getByRole('button', { name: 'Hide "Some goals are past their deadline." for 30 days' }));
    expect(reportApi.dismissInsightAPICall).toHaveBeenCalledWith('u1', 'GOALS_OVERDUE', '_', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.queryByText('Some goals are past their deadline.')).toBeNull();
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    await waitFor(() => expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('Some goals are past their deadline.'));
  });

  test('a failed hide puts the insight back and shows an error', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok, err) => err({}));
    renderPage();
    userEvent.click(screen.getByRole('button', { name: /^Hide "Some values/ }));
    expect(await screen.findByText("We couldn't hide that. Please try again.")).toBeInTheDocument();
    expect(screen.getByText('Some values have no goals yet.')).toBeInTheDocument();
  });

  test('nothing to fix', () => {
    renderPage({ report: { ...REPORT, insights: { problems: [], top: [], wins: [] } } });
    expect(screen.getByText('Nothing to fix right now. Nice work!')).toBeInTheDocument();
  });

  test('shows loading, then a load error', () => {
    let fail;
    reportApi.getReportV2APICall.mockImplementation((u, tk, ok, err) => { fail = err; });
    reportApi.listReportSnapshotsAPICall.mockImplementation(() => {});
    logApi.getActionLogsAPICall.mockImplementation(() => {});
    render(<MemoryRouter><FeedbackProvider><ReportPage /></FeedbackProvider></MemoryRouter>);
    expect(screen.getByRole('status')).toHaveTextContent('Loading your report…');
    act(() => fail({}));
    expect(screen.getByText("We couldn't load the report. Please try again later.")).toBeInTheDocument();
  });

  test('value cards (I-02.10): most important first, labelled bars, status chip with text, CTA and sparkline', () => {
    renderPage();
    expect(logApi.getActionLogsAPICall).toHaveBeenCalledWith('u1', day(55), day(0), PROFILE.token, expect.any(Function), expect.any(Function));
    const cards = within(screen.getByRole('region', { name: 'Your values' })).getAllByRole('listitem');
    expect(cards.map((c) => within(c).getByRole('heading').textContent)).toEqual(['Health', 'Family', 'Fun']);
    const [health, family, fun] = cards;
    expect(within(health).getByText('Needs attention')).toBeInTheDocument();
    expect(within(health).getByText('50%')).toBeInTheDocument();
    expect(within(health).getByText('20%')).toBeInTheDocument();
    expect(within(health).getByRole('link', { name: 'Plan an action: Health' })).toHaveAttribute('href', '/app/values/v2');
    expect(within(health).getByRole('img', { name: /last 8 weeks \(oldest first\): 0, 0, 0, 0, 0, 0, 0, 2/ })).toBeInTheDocument();
    expect(within(family).getByText('Over-invested')).toBeInTheDocument();
    expect(within(family).getByRole('link', { name: 'Review importance: Family' })).toHaveAttribute('href', '/app/values');
    expect(within(fun).getByText('No goals')).toBeInTheDocument();
    expect(within(fun).getByRole('link', { name: 'Add a goal: Fun' })).toHaveAttribute('href', '/app/values/v3');
  });

  test('aligned values have no CTA; values missing from the metrics are left out', () => {
    renderPage({ report: { ...REPORT, metrics: { ...REPORT.metrics, by_value: { v1: { importance: 1, effort: 1, status: 'aligned' } } } } });
    const cards = within(screen.getByRole('region', { name: 'Your values' })).getAllByRole('listitem');
    expect(cards).toHaveLength(1);
    expect(within(cards[0]).getByText('Aligned')).toBeInTheDocument();
    expect(within(cards[0]).queryByRole('link')).toBeNull();
    expect(weeklyDoneByValue([{ value_id: 'v1', occurrence_date: day(-1), status: 'done' }], TODAY)).toEqual({});
  });

  test('helpers', () => {
    expect(trendOf(70, null)).toBeNull();
    expect(trendOf(null, { alignment: 60 })).toBeNull();
    expect(trendOf(60, { alignment: 66, created_at: 'x' })).toEqual({ key: 'down', delta: 6, date: 'x' });
    expect(trendOf(60, { alignment: 60 }).key).toBe('same');
    expect(insightCta(insight('GOALS_WITHOUT_TARGETS', ['g2'])).to).toBe('/app/goals/g2');
    expect(insightCta(insight('GOALS_NO_ACTIONS', [])).to).toBe('/app/values');
    expect(insightCta(insight('GOALS_STALE', ['g3'])).labelKey).toBe('cta.check_in');
    expect(insightCta(insight('GOALS_DUE_SOON', ['g4'])).labelKey).toBe('cta.open_goal');
    expect(insightCta(insight('VALUES_WITHOUT_GOALS', [])).to).toBe('/app/values');
  });

  test('no axe violations', async () => {
    const { container } = renderPage();
    expect(await axeViolations(container)).toEqual([]);
  });
});
