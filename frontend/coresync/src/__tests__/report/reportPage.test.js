import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ReportPage, { insightCta, trendOf, withoutEntity } from '../../report/ReportPage';
import { checklistRows } from '../../report/HealthChecklist';
import { importanceDistribution, ongoingPerValue } from '../../report/FocusAndWins';
import { effortWhy } from '../../report/HowCalculated';
import { reasonText } from '../../report/Compare';
import { insightText } from '../../report/insightText';
import * as logApi from '../../util/api/actionLog.api';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../util/api/actionLog.api');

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
  rhythm: {
    from: '2026-09-07', to: '2026-11-29',
    days: { expected: Array(84).fill(1), done: Array(84).fill(0).map((_, i) => (i % 3 ? 1 : 0)), skipped: Array(84).fill(0) },
    by_weekday: [{ expected: 12, done: 11 }, ...Array(5).fill({ expected: 12, done: 8 }), { expected: 12, done: 2 }],
    best_weekday: 0, weak_weekday: 6,
    by_value: { v2: { expected: 12, done: 7, skipped: 1, weekly: [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0], [0, 3], [1, 3], [2, 3]] } },
    top_action: { action_id: 'a1', title: 'Evening walk', done: 12, expected: 12 },
    weak_action: { action_id: 'a2', title: 'Yoga', done: 0, expected: 6 },
    periods: { days: 28, recent: { expected: 28, done: 18, rate: 0.64 }, before: { expected: 28, done: 14, rate: 0.51 } },
    streak: 2,
  },
  insights: {
    problems: PROBLEMS,
    top: [insight('GOALS_OVERDUE', ['g1', 'g2'], 15, { count: 2 }), insight('VALUES_WITHOUT_GOALS', ['v2'], 8, { count: 1 }), insight('FOCUS', [], 4)],
    wins: [insight('WINS', ['g4', 'gone'], 5, { count: 2, days: 30 })],
  },
};

function renderPage({ report = REPORT, snapshots = [{ id: 'r1', created_at: '2026-11-03T08:00:00', alignment: 64 }], updateGoal = vi.fn(), path = '/app/report' } = {}) {
  reportApi.getReportV2APICall.mockImplementation((u, tk, ok) => ok(report));
  reportApi.listReportSnapshotsAPICall.mockImplementation((u, limit, tk, ok) => ok(snapshots));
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
    userEvent.click(screen.getByRole('button', { name: 'Hide "2 goals are past their deadline."' }));
    expect(reportApi.dismissInsightAPICall).toHaveBeenCalledWith('u1', 'GOALS_OVERDUE', '_', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.queryByText('2 goals are past their deadline.')).toBeNull();
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    await waitFor(() => expect(within(screen.getByRole('region', { name: 'Next steps' })).getAllByRole('listitem')[0]).toHaveTextContent('2 goals are past their deadline.'));
  });

  test('a failed hide puts the insight back and shows an error', async () => {
    reportApi.dismissInsightAPICall.mockImplementation((u, code, id, tk, ok, err) => err({}));
    renderPage();
    userEvent.click(screen.getByRole('button', { name: /^Hide "1 value/ }));
    expect(await screen.findByText("We couldn't hide that. Please try again.")).toBeInTheDocument();
    expect(screen.getByText('1 value has no goals yet.')).toBeInTheDocument();
  });

  test('nothing to fix', () => {
    renderPage({ report: { ...REPORT, insights: { problems: [], top: [], wins: [] } } });
    expect(screen.getAllByText('Nothing to fix right now. Nice work!')).toHaveLength(2);     // best move, next steps
  });

  test('I-02.27: score, best move and values first; the rest is in Details, remembered and opened for printing', () => {
    localStorage.clear();
    const { unmount } = renderPage();
    const details = screen.getByRole('heading', { name: 'Details' }).closest('details');
    const inside = (name) => details.contains(screen.getByRole('heading', { name }));
    expect(['Summary', 'Best next move', 'Your values'].map((n) => details.contains(screen.getByRole('region', { name: n })))).toEqual([false, false, false]);
    expect(['Next steps', 'Goal health', 'Focus', 'Wins', 'Your rhythm'].every(inside)).toBe(true);
    expect(details.open).toBe(false);
    act(() => { window.dispatchEvent(new Event('beforeprint')); });
    expect(details.open).toBe(true);
    unmount();
    const again = renderPage();                                       // printing isn't the user's choice
    const summary = () => screen.getByRole('heading', { name: 'Details' }).closest('summary');
    expect(summary().closest('details').open).toBe(false);
    userEvent.click(summary());
    expect(summary().closest('details').open).toBe(true);
    again.unmount();
    renderPage();
    expect(summary().closest('details').open).toBe(true);
    localStorage.clear();
  });

  test('I-02.27: the best move is the biggest one, else the first next step, and the only filled button', () => {
    const { container, unmount } = renderPage({ report: { ...REPORT, moves: [{ code: 'MOVE_ADD_WEEKLY_ACTION', value_id: 'v2', from: 72, to: 79, goal_id: 'g2' }] } });
    expect(within(screen.getByRole('region', { name: 'Best next move' })).getByText('Plan one more weekly action for Health: 72 → 79')).toBeInTheDocument();
    expect(container.querySelectorAll('.btn-primary')).toHaveLength(1);
    unmount();
    renderPage({ report: { ...REPORT, moves: [] } });
    const best = within(screen.getByRole('region', { name: 'Best next move' }));
    expect(best.getByText('2 goals are past their deadline.')).toBeInTheDocument();
    expect(best.getByRole('link')).toHaveClass('btn-primary');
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

  test('value cards (I-02.10): most important first, labelled bars, status chip with text, CTA and follow-through', () => {
    renderPage();
    expect(logApi.getActionLogsAPICall).not.toHaveBeenCalled();                      // RP-03: one request less
    const cards = within(screen.getByRole('region', { name: 'Your values' })).getAllByRole('listitem');
    expect(cards.map((c) => within(c).getByRole('heading').textContent)).toEqual(['Health', 'Family', 'Fun']);
    const [health, family, fun] = cards;
    expect(within(health).getByText('Needs attention')).toBeInTheDocument();
    expect(within(health).getByText('50%')).toBeInTheDocument();
    expect(within(health).getByText('20%')).toBeInTheDocument();
    expect(within(health).getByRole('link', { name: 'Plan an action: Health' })).toHaveAttribute('href', '/app/values/v2');
    expect(within(health).getByText('7 of 12 planned done, 4 weeks')).toBeInTheDocument();
    expect(within(health).getByRole('img', { name: /last 8 weeks \(oldest first\): –, –, –, –, –, 0\/3, 1\/3, 2\/3/ })).toBeInTheDocument();
    expect(within(family).queryByText(/planned done/)).toBeNull();                 // no rhythm for that value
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
    userEvent.click(region().getByRole('button', { name: 'Hide "Read more: no actions planned"' }));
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

  test('Your rhythm (RP-03): heatmap table with a text per day, legend and the plain sentences', () => {
    renderPage();
    const rhythm = screen.getByRole('region', { name: 'Your rhythm' });
    const table = within(rhythm).getByRole('table');
    expect(within(table).getAllByRole('rowheader')).toHaveLength(7);
    expect(within(table).getAllByText(/: 1 of 1 done\./).length).toBe(56);
    expect(within(table).getAllByText(/: 0 of 1 done\./).length).toBe(28);
    expect(rhythm).toHaveTextContent('Your strongest day is Monday (11 of 12 done); the weakest is Sunday (2 of 12).');
    expect(rhythm).toHaveTextContent('Most reliable: Evening walk (12 of 12 done in the last 28 days).');
    expect(rhythm).toHaveTextContent('Hardest to keep up: Yoga (0 of 6 done).');
    expect(rhythm).toHaveTextContent('Last 28 days: 64% done; the 28 days before: 51%.');
  });

  test('Your rhythm: nothing planned says so; an old payload without rhythm shows no card', () => {
    const { unmount } = renderPage({ report: { ...REPORT, rhythm: { ...REPORT.rhythm, days: { expected: [], done: [], skipped: [] } } } });
    expect(screen.getByText('Your rhythm appears once you plan repeating actions.')).toBeInTheDocument();
    unmount();
    renderPage({ report: { ...REPORT, rhythm: undefined } });
    expect(screen.queryByRole('region', { name: 'Your rhythm' })).toBeNull();
  });

  test('ACTION_NEVER_DONE (RP-03): names the action, counts the rest, links to its goal', () => {
    const never = { code: 'ACTION_NEVER_DONE', severity: 2, entity_ids: ['a2', 'a3'], priority: 20,
      params: { count: 2, days: 28, first: { action_id: 'a2', goal_id: 'g3', title: 'Yoga', expected: 6 } } };
    renderPage({ report: { ...REPORT, insights: { ...REPORT.insights, top: [never] } } });
    const steps = within(screen.getByRole('region', { name: 'Next steps' }));
    expect(steps.getByText('You planned “Yoga” 6 times in 28 days and haven’t done it yet. Change its schedule, make it smaller, or drop it. 1 more action is in the same spot.')).toBeInTheDocument();
    expect(steps.getByRole('link', { name: 'Change the plan' })).toHaveAttribute('href', '/app/goals/g3');
    expect(insightText((k, p) => `${k}:${p.count}`, { ...never, params: { count: 2, days: 28 } })).toBe('code.action_never_done_count:2');
  });

  test('RP-04: Biggest moves come before Next steps; "Try it yourself" is collapsed at the end', () => {
    renderPage({ report: { ...REPORT, moves: [{ code: 'MOVE_ADD_WEEKLY_ACTION', value_id: 'v2', goal_id: 'g2', from: 72, to: 79 }] } });
    const headings = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent);
    expect(headings.indexOf('Biggest moves')).toBe(headings.indexOf('Next steps') - 1);
    expect(within(screen.getByRole('region', { name: 'Biggest moves' })).getByText('Plan one more weekly action for Health: 72 → 79')).toBeInTheDocument();
    expect(screen.getByText('Try it yourself').closest('details')).not.toHaveAttribute('open');
  });

  test('RI-002: the report_simulator rollout flag off hides "Try it yourself"', () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { flags: { report_simulator: false } } });
    renderPage();
    expect(screen.queryByText('Try it yourself')).toBeNull();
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

  test('RP-02: what moved the score replaces the score line; points bar and value card points add up', () => {
    reportApi.explainScoreAPICall.mockImplementation((u, a, b, tk, ok) => ok({
      reasons: [{ code: 'SCORE_CHANGED', params: { delta: 8, since: '2026-11-03T08:00:00' } }, { code: 'TARGETS_ADDED', params: { count: 2 } }],
      alignment: { from: 64, to: 72, delta: 8 },
      by_value: { v2: { title: 'Health', points: { from: 24, to: 15, delta: -9 }, weight: { from: 5, to: 5 }, events: {} },
        v1: { title: 'Family', points: { from: 9, to: 10, delta: 1 }, weight: { from: 4, to: 4 }, events: {} } },
    }));
    const withPoints = { ...REPORT, metrics: { ...REPORT.metrics, by_value: {
      v1: { ...REPORT.metrics.by_value.v1, points_lost: 10, direction: 'over' },
      v2: { ...REPORT.metrics.by_value.v2, points_lost: 15, direction: 'under' },
      v3: { ...REPORT.metrics.by_value.v3, points_lost: 3, direction: 'under' },
    } } };
    renderPage({ report: withPoints });
    const summary = within(screen.getByRole('region', { name: 'Summary' }));
    expect(summary.getByText('64 → 72 (+8)')).toBeInTheDocument();
    expect(summary.queryByText(/^Score \+8 since/)).toBeNull();
    expect(summary.getByText('You added targets to 2 goals.')).toBeInTheDocument();
    expect(summary.getByRole('link', { name: 'Health' })).toHaveAttribute('href', '#report-value-v2');
    const values = within(screen.getByRole('region', { name: 'Your values' }));
    expect(values.getByText('\u221215 points')).toBeInTheDocument();
    expect(values.getByText('\u221210 points')).toBeInTheDocument();
    expect(values.getByText('\u22123 points')).toBeInTheDocument();                  // 15 + 10 + 3 = 100 − 72
  });

  test('compare (RP-01): the report page links to the compare page', () => {
    renderPage();
    const card = screen.getByRole('region', { name: 'Compare reports' });
    expect(within(card).getByRole('link', { name: 'Compare reports' })).toHaveAttribute('href', '/app/report/compare');
    expect(reportApi.compareReportsAPICall).not.toHaveBeenCalled();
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
