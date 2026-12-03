import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ReportPage, { insightCta, trendOf, withoutEntity } from '../../report/ReportPage';
import { checklistRows } from '../../report/HealthChecklist';
import { importanceDistribution, ongoingPerValue } from '../../report/FocusAndWins';
import { effortWhy } from '../../report/HowCalculated';
import { reasonText } from '../../report/Compare';
import { weeklyDoneByValue } from '../../report/ValueCards';
import * as logApi from '../../util/api/actionLog.api';
import { formatIsoDay } from '../../util/dates';
import { subDays } from 'date-fns';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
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

const insight = (code, entityIds, priority, params = {}) => ({ code, severity: 2, entity_ids: entityIds, params, priority });
const GOALS = [
  { ...GOAL, _id: 'g1', title: 'Weekly dinner' },
  { ...GOAL, _id: 'g2', title: 'Run 5k' },
  { ...GOAL, _id: 'g3', title: 'Read more' },
  { ...GOAL, _id: 'g4', title: 'Learn guitar', weight: 5, value_id: 'v2', achieved: true, deadline: '2026-11-01T00:00:00' },
];
const PROBLEMS = [
  insight('GOALS_WITHOUT_TARGETS', ['g2'], 10, { count: 1, missing: { g2: ['min', 'max'] } }),
  insight('GOALS_OVERDUE', ['g1', 'gone'], 15, { count: 2 }),
  insight('GOALS_NO_ACTIONS', ['g3'], 6, { count: 1 }),
  insight('GOALS_STALE', ['g3'], 5, { count: 1, days: 30 }),
  insight('GOALS_DUE_SOON', ['g2'], 4, { count: 1, days: 14 }),
  insight('VALUES_WITHOUT_GOALS', ['v3'], 2, { count: 1 }),
  insight('FOCUS', [], 3, { reasons: ['too_many_ongoing_goals'], goal_importance: { 3: 3 } }),
];
const REPORT = {
  algorithm_version: 1,
  metrics: {
    alignment: 72, follow_through: 0.75, effort_basis: 'blend',
    by_value: {
      v1: { importance: 0.4, effort: 0.6, status: 'over_invested' },
      v2: { importance: 0.5, effort: 0.2, status: 'needs_attention',
        inputs: { weight: 5, total_weight: 10, planned: 2, planned_total: 10, done: 1, done_total: 5, goals: 1, goals_total: 4 } },
      v3: { importance: 0.1, effort: 0.1, status: 'none' },
    },
  },
  inputs_summary: { follow_through: { done: 9, expected: 12, from: '2026-10-31', to: '2026-11-27' }, rules: { STALE_AFTER_DAYS: 21 } },
  insights: {
    problems: PROBLEMS,
    top: [insight('GOALS_OVERDUE', ['g1', 'g2'], 15, { count: 2 }), insight('VALUES_WITHOUT_GOALS', ['v2'], 8, { count: 1 }), insight('FOCUS', [], 4)],
    wins: [insight('WINS', ['g4', 'gone'], 5, { count: 2, days: 30 })],
  },
};

function renderPage({ report = REPORT, snapshots = [{ id: 'r1', created_at: '2026-11-03T08:00:00', alignment: 64 }], updateGoal = vi.fn(), path = '/app/report' } = {}) {
  reportApi.getReportV2APICall.mockImplementation((u, tk, ok) => ok(report));
  reportApi.listReportSnapshotsAPICall.mockImplementation((u, limit, tk, ok) => ok(snapshots));
  logApi.getActionLogsAPICall.mockImplementation((u, from, to, tk, ok) => ok([
    { value_id: 'v2', occurrence_date: day(0), status: 'done' },
    { value_id: 'v2', occurrence_date: day(1), status: 'done' },
    { value_id: 'v2', occurrence_date: day(8), status: 'skipped' },
    { value_id: 'v1', occurrence_date: day(50), status: 'done' },
  ]));
  return render(<MemoryRouter initialEntries={[path]}><FeedbackProvider><ReportPage values={VALUES} goals={GOALS} updateGoal={updateGoal} /></FeedbackProvider></MemoryRouter>);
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
    expect(within(steps[0]).getByText('2 goals are past their deadline.')).toBeInTheDocument();
    expect(within(steps[0]).getByRole('link', { name: 'Update deadline' })).toHaveAttribute('href', '/app/goals/g1');
    expect(within(steps[1]).getByRole('link', { name: 'Add a goal' })).toHaveAttribute('href', '/app/values/v2');
    expect(within(steps[2]).getByRole('link', { name: 'Review importance' })).toHaveAttribute('href', '/app/values');
  });

  test('"Hide for 30 days" dismisses the whole insight; Undo puts it back in order', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    reportApi.restoreInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    renderPage();
    userEvent.click(screen.getByRole('button', { name: 'Hide for 30 days: "2 goals are past their deadline."' }));
    expect(reportApi.dismissInsightAPICall).toHaveBeenCalledWith('u1', 'GOALS_OVERDUE', '_', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.queryByText('2 goals are past their deadline.')).toBeNull();
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    await waitFor(() => expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('2 goals are past their deadline.'));
  });

  test('a failed hide puts the insight back and shows an error', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok, err) => err({}));
    renderPage();
    userEvent.click(screen.getByRole('button', { name: /^Hide for 30 days: "1 value/ }));
    expect(await screen.findByText("We couldn't hide that. Please try again.")).toBeInTheDocument();
    expect(screen.getByText('1 value has no goals yet.')).toBeInTheDocument();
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

  test('goal health checklist (I-02.11): a row per goal problem, Fix opens the right editor', () => {
    renderPage();
    const rows = within(screen.getByRole('region', { name: 'Goal health' })).getAllByRole('listitem');
    expect(rows.map((r) => r.querySelector('span').textContent)).toEqual([
      'Weekly dinner: past its deadline', 'Run 5k: due within 14 days', 'Run 5k: missing minimum, stretch',
      'Read more: no actions planned', 'Read more: no check-ins for 30 days',
    ]);
    expect(within(rows[0]).getByRole('link', { name: 'Update deadline: Weekly dinner' })).toHaveAttribute('href', '/app/goals/g1?edit=deadline');
    expect(within(rows[1]).getByRole('link', { name: 'Open goal: Run 5k' })).toHaveAttribute('href', '/app/goals/g2');
    expect(within(rows[2]).getByRole('link', { name: 'Add targets: Run 5k' })).toHaveAttribute('href', '/app/goals/g2?edit=targets');
    expect(within(rows[3]).getByRole('link', { name: 'Plan an action: Read more' })).toHaveAttribute('href', '/app/goals/g3?edit=action&level=min');
    expect(within(rows[0]).getByRole('button', { name: 'Mark achieved: Weekly dinner' })).toBeInTheDocument();
    expect(within(rows[1]).queryByRole('button', { name: /Mark achieved/ })).toBeNull();
  });

  test('overdue goals can be marked achieved from the checklist', async () => {
    const updateGoal = vi.fn((u, id, data, tk, ok) => ok({}));
    renderPage({ updateGoal });
    userEvent.click(screen.getByRole('button', { name: 'Mark achieved: Weekly dinner' }));
    expect(updateGoal).toHaveBeenCalledWith('u1', 'g1', { achieved: true }, PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText("'Weekly dinner' is achieved. Well done!")).toBeInTheDocument();
    expect(within(screen.getByRole('region', { name: 'Goal health' })).queryByText(/past its deadline/)).toBeNull();
  });

  test('a checklist row hides for 30 days per goal, with Undo', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    reportApi.restoreInsightAPICall.mockImplementation((u, code, id, tk, ok) => ok({}));
    renderPage();
    const region = () => within(screen.getByRole('region', { name: 'Goal health' }));
    userEvent.click(region().getByRole('button', { name: 'Hide for 30 days: "Read more: no actions planned"' }));
    expect(reportApi.dismissInsightAPICall).toHaveBeenCalledWith('u1', 'GOALS_NO_ACTIONS', 'g3', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(region().queryByText(/no actions planned/)).toBeNull();
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    expect(await region().findByText(/no actions planned/)).toBeInTheDocument();
  });

  test('healthy goals show the empty state', () => {
    renderPage({ report: { ...REPORT, insights: { ...REPORT.insights, problems: [] } } });
    expect(screen.getByText('All your goals look healthy.')).toBeInTheDocument();
  });

  test('Focus (I-02.12): one advice sentence, accessible importance chart, ongoing goals per value', () => {
    renderPage();
    const focus = within(screen.getByRole('region', { name: 'Focus' }));
    expect(focus.getByText('Too many ongoing goals.')).toBeInTheDocument();
    expect(focus.getByText(/Open goals by importance/).tagName).toBe('FIGCAPTION');
    const table = focus.getByRole('table');
    expect(within(table).getAllByRole('row').map((r) => r.textContent)).toEqual(['ImportanceGoals', '10', '20', '33', '40', '50']);
    expect(focus.getByText(': 3 ongoing goals', { exact: false })).toBeInTheDocument();
    expect(focus.getByRole('link', { name: 'Family' })).toHaveAttribute('href', '/app/values/v1');
  });

  test('Wins (I-02.12): streak and goals achieved recently', () => {
    renderPage();
    const wins = within(screen.getByRole('region', { name: 'Wins' }));
    expect(wins.getByText('2-day check-in streak. Keep it going!')).toBeInTheDocument();
    expect(wins.getByText('1 goal achieved in the last 30 days:')).toBeInTheDocument();
    expect(wins.getByRole('link', { name: 'Learn guitar' })).toHaveAttribute('href', '/app/goals/g4');
  });

  test('without a FOCUS insight or wins there is no advice and a friendly empty state', () => {
    renderPage({ report: { ...REPORT, insights: { problems: [], top: [], wins: [] } } });
    expect(within(screen.getByRole('region', { name: 'Focus' })).queryByRole('strong')).toBeNull();
    expect(screen.queryByText('Too many ongoing goals.')).toBeNull();
    expect(screen.getByText('No goals achieved recently. Every check-in counts.')).toBeInTheDocument();
    expect(importanceDistribution([{ weight: 9 }, { weight: 2 }, { weight: 2, achieved: true }])).toEqual({ 1: 0, 2: 1, 3: 0, 4: 0, 5: 0 });
    expect(ongoingPerValue(VALUES, [])).toEqual([]);
  });

  test('"How is this calculated?" (I-02.13): collapsed, with the user\'s own numbers and the rules', () => {
    renderPage();
    const how = screen.getByText('How is this calculated?').closest('details');
    expect(how).not.toHaveAttribute('open');
    userEvent.click(screen.getByText('How is this calculated?'));
    expect(how).toHaveAttribute('open');
    const text = how.textContent;
    expect(text).toContain('Your score is 72 out of 100.');
    expect(text).toContain('Effort is half planned');
    expect(text).toContain('Health: importance 5 of 10 = 50%; effort: planned 2 of 10, done 1 of 5 → 20%.');
    expect(text).toContain('9 check-ins done of 12 expected from');
    expect(text).toContain('no check-ins for 21 days');                 // rules from the report win over defaults
    expect(text).toContain('top 3 next steps');
  });

  test('effort explanation follows the engine basis', () => {
    const t = (key, p) => `${key}|${p.share}`;
    expect(effortWhy(t, 'planned', {}, 0.5)).toBe('how.effort_planned|50%');
    expect(effortWhy(t, 'done', {}, 0.25)).toBe('how.effort_done|25%');
    expect(effortWhy(t, 'goals', {}, 1)).toBe('how.effort_goals|100%');
  });

  test('Save as PDF opens every collapsed section and prints (I-02.15)', () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => {});
    renderPage();
    const details = [...document.querySelectorAll('details')];
    expect(details.length).toBeGreaterThan(1);
    userEvent.click(screen.getByRole('button', { name: 'Save as PDF' }));
    expect(print).toHaveBeenCalled();
    details.forEach((item) => expect(item.open).toBe(true));
    details.forEach((item) => { item.open = false; });
    act(() => { window.dispatchEvent(new Event('beforeprint')); });   // Ctrl+P too
    details.forEach((item) => expect(item.open).toBe(true));
    print.mockRestore();
  });

  test('"Why it changed" on the summary card (I-02.24)', () => {
    reportApi.explainScoreAPICall.mockImplementation((u, a, b, tk, ok) => ok({ reasons: [
      { code: 'SCORE_CHANGED', params: { delta: 8, since: '2026-11-03T08:00:00' } },
      { code: 'TARGETS_ADDED', params: { count: 2 } },
      { code: 'VALUE_STATUS_CHANGED', params: { title: 'Health', from: 'needs_attention', to: 'aligned' } },
    ] }));
    renderPage();
    expect(reportApi.explainScoreAPICall).toHaveBeenCalledWith('u1', null, null, PROFILE.token, expect.any(Function), expect.any(Function));
    const summary = within(screen.getByRole('region', { name: 'Summary' }));
    expect(summary.getByRole('heading', { name: 'Why it changed' })).toBeInTheDocument();
    expect(summary.getByText(/^Score \+8 since/)).toBeInTheDocument();
    expect(summary.getByText('You added targets to 2 goals.')).toBeInTheDocument();
    expect(summary.getByText('Health: Needs attention → Aligned')).toBeInTheDocument();
  });

  test('compare (I-02.19): defaults to the latest two snapshots, keeps the pair in the URL, shows the diff', async () => {
    const snaps = [
      { id: 'r3', created_at: '2026-11-22T08:00:00', trigger: 'weekly', alignment: 72 },
      { id: 'r2', created_at: '2026-11-15T08:00:00', trigger: 'weekly', alignment: 64 },
      { id: 'r1', created_at: '2026-11-08T08:00:00', trigger: 'manual', alignment: 60 },
    ];
    reportApi.compareReportsAPICall.mockImplementation((u, a, b, tk, ok) => ok({
      a: { id: a, created_at: '2026-11-15T08:00:00' }, b: { id: b, created_at: '2026-11-22T08:00:00' }, same_algorithm: true,
      values_added: [{ id: 'v9', title: 'Art' }], values_removed: [], goals_added: ['g2', 'gx'], goals_removed: ['g7'],
      goals_achieved: ['g4'], goals_with_new_targets: [], status_changes: [], by_value: {},
      alignment: { from: 64, to: 72, delta: 8 }, follow_through: { from: 0.5, to: 0.75, delta: 0.25 }, check_ins_done: {},
    }));
    reportApi.explainScoreAPICall.mockImplementation((u, a, b, tk, ok) => ok({ reasons: a ? [{ code: 'GOALS_ADDED', params: { count: 2 } }] : [] }));
    renderPage({ snapshots: snaps });
    await waitFor(() => expect(reportApi.compareReportsAPICall).toHaveBeenCalledWith('u1', 'r2', 'r3', PROFILE.token, expect.any(Function), expect.any(Function)));
    const section = screen.getByText('Compare reports').closest('details');
    expect(within(section).getByLabelText('From')).toHaveValue('r2');
    expect(within(section).getByLabelText('To')).toHaveValue('r3');
    expect(within(section).getByText('Alignment: 64 → 72')).toBeInTheDocument();
    expect(within(section).getByText('Follow-through: 50% → 75%')).toBeInTheDocument();
    expect(within(section).getByText('Values added: Art')).toBeInTheDocument();
    expect(within(section).getByText('2 goals added: Run 5k')).toBeInTheDocument();
    expect(within(section).getByText('1 goal removed')).toBeInTheDocument();
    expect(within(section).getByText('1 goal achieved: Learn guitar')).toBeInTheDocument();
    expect(within(section).getByText('You added 2 goals.')).toBeInTheDocument();
    userEvent.selectOptions(within(section).getByLabelText('From'), 'r3');
    expect(await within(section).findByText('Choose two different reports.')).toBeInTheDocument();
    userEvent.selectOptions(within(section).getByLabelText('From'), 'r1');
    await waitFor(() => expect(reportApi.compareReportsAPICall).toHaveBeenLastCalledWith('u1', 'r1', 'r3', PROFILE.token, expect.any(Function), expect.any(Function)));
  });

  test('compare: a shared ?a=&b= link opens the section; fewer than two reports says so; errors show', async () => {
    reportApi.compareReportsAPICall.mockImplementation((u, a, b, tk, ok, err) => err({}));
    const { unmount } = renderPage({ path: '/app/report?a=r1&b=r2', snapshots: [{ id: 'r1' }, { id: 'r2' }] });
    const section = screen.getByText('Compare reports').closest('details');
    expect(section).toHaveAttribute('open');
    expect(await within(section).findByRole('alert')).toHaveTextContent("We couldn't compare these reports.");
    unmount();
    renderPage({ snapshots: [] });
    expect(screen.getByText(/You need at least two saved reports/)).toBeInTheDocument();
    expect(reasonText((k, p) => p.defaultValue || k, { code: 'NEW_CODE', params: {} })).toBe('NEW_CODE');
  });

  test('[I-07.14] compare is replaced by an upgrade prompt when the plan excludes it', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'reports.compare': false } } });
    renderPage({ snapshots: [{ id: 'r1' }, { id: 'r2' }] });
    expect(screen.getByRole('region', { name: 'Summary' })).toBeInTheDocument();
    expect(screen.queryByText('Compare reports')).not.toBeInTheDocument();
    expect(screen.getByRole('note')).toHaveTextContent('Comparing reports: not included in your plan.');   // I-07.13
    expect(reportApi.compareReportsAPICall).not.toHaveBeenCalled();
  });

  test('checklist helpers', () => {
    expect(checklistRows(PROBLEMS, GOALS).map((r) => r.code)).toEqual(['GOALS_OVERDUE', 'GOALS_DUE_SOON', 'GOALS_WITHOUT_TARGETS', 'GOALS_NO_ACTIONS', 'GOALS_STALE']);
    expect(withoutEntity(PROBLEMS, null, 'g3').map((i) => i.code)).not.toContain('GOALS_STALE');
    expect(withoutEntity(PROBLEMS, 'GOALS_OVERDUE', 'g1').find((i) => i.code === 'GOALS_OVERDUE').entity_ids).toEqual(['gone']);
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

test('report_v2 flag off (I-14.09) hides the weekly review and history links', async () => {
  useAuth.mockReturnValue({ profile: PROFILE, entitlements: { flags: { report_v2: false } } });
  renderPage();
  expect(await screen.findByRole('button', { name: /pdf/i })).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Weekly review' })).toBeNull();
  expect(screen.queryByRole('link', { name: 'History' })).toBeNull();
});
