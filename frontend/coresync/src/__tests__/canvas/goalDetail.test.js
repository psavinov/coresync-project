import { fireEvent, act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import GoalDetail, { deadlineState, editorFromSearch, nextReached, weeklyDone } from '../../canvas/GoalDetail';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { ACTION, GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import { formatIsoDay } from '../../util/dates';
import { subDays } from 'date-fns';
import * as notificationApi from '../../util/api/notification.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/notification.api', () => ({ setNotificationModeAPICall: vi.fn() }));

const TODAY = new Date();
const day = (ago) => formatIsoDay(subDays(TODAY, ago));
const ACTIONS = [
  { ...ACTION, _id: 'a1', type: 'min', summary: 'Call mom', repeat: true, repeat_rule: 'weekly', end_date: null, duration_minutes: 60 },
  { ...ACTION, _id: 'a2', type: 'max', summary: 'Visit', repeat: false, notify: false },
];

function renderDetail(goal = GOAL, updateGoal = vi.fn(), extra = {}, search = '') {
  const props = {
    goal, value: VALUE, goals: [goal, { ...GOAL, _id: 'g2', title: 'Sunday lunch', parent_goal_id: goal._id }],
    actions: ACTIONS, updateGoal, addGoal: vi.fn(), deleteGoal: vi.fn(), reloadGoals: vi.fn(),
    addAction: vi.fn(), updateAction: vi.fn(), deleteAction: vi.fn(), ...extra,
  };
  const utils = render(
    <MemoryRouter initialEntries={[`/app/goals/${goal._id}${search}`]}>
      <FeedbackProvider>
        <Routes>
          <Route path="/app/goals/:goalId" element={<GoalDetail {...props} />} />
          <Route path="/app/values/:valueId" element={<p>value page</p>} />
        </Routes>
      </FeedbackProvider>
    </MemoryRouter>,
  );
  return { ...utils, ...props };
}

const surfaces = () => document.querySelectorAll('[data-editor-surface]');
// Opens an action's menu and returns a query scoped to it (closed menus stay in the DOM).
const openMenu = (summary) => {
  const toggle = screen.getByRole('button', { name: `Options for "${summary}"` });
  userEvent.click(toggle);
  return within(toggle.closest('.dropdown'));
};

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  fetch.mockReturnValue(jsonResponse([
    { action_id: 'a1', occurrence_date: day(0), status: 'done' },
    { action_id: 'a1', occurrence_date: day(8), status: 'done' },
    { action_id: 'a1', occurrence_date: day(9), status: 'skipped' },
  ]));
});

describe('GoalDetail (I-04.09)', () => {
  describe('counted in numbers (I-04.33)', () => {
    const COUNTED = { ...GOAL, reached: 'max', measure: { unit: 'runs', min: 5, mid: 20, max: 40 } };
    const answer = (progress) => fetch.mockImplementation((url) => jsonResponse(
      String(url).includes('/goal-progress') ? { goals: { [GOAL._id]: progress } } : []));

    test('progress to the next level; the level follows the check-ins, with nothing to tick', async () => {
      answer({ total: 12, reached: 'min' });
      const { container } = renderDetail(COUNTED);
      expect(await screen.findByText('12 of 20 runs')).toBeInTheDocument();
      expect(container.querySelector('[data-reached]')).toHaveAttribute('data-reached', 'min');
      expect(screen.getByText(/^40 runs/)).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /reached$/ })).toBeNull();
      expect(await axeViolations(container)).toEqual([]);
    });

    test('numbers just added: the progress is asked for again once the goal is saved (B-126)', async () => {
      fetch.mockImplementation((url) => jsonResponse(String(url).includes('/goal-progress') ? { goals: {} } : []));   // not saved yet
      const goalPage = (goal) => (
        <MemoryRouter><FeedbackProvider>
          <GoalDetail goal={goal} value={VALUE} goals={[goal]} actions={[]} updateGoal={vi.fn()} addGoal={vi.fn()} deleteGoal={vi.fn()}
            reloadGoals={vi.fn()} addAction={vi.fn()} updateAction={vi.fn()} deleteAction={vi.fn()} />
        </FeedbackProvider></MemoryRouter>
      );
      const { rerender } = render(goalPage({ ...COUNTED, version: 1 }));
      await waitFor(() => expect(fetch.mock.calls.some(([url]) => String(url).includes('/goal-progress'))).toBe(true));
      expect(screen.queryByText(/of 5 runs/)).toBeNull();
      answer({ total: 0, reached: null });
      rerender(goalPage({ ...COUNTED, version: 2 }));
      expect(await screen.findByText('0 of 5 runs')).toBeInTheDocument();
    });

    test('all levels reached', async () => {
      answer({ total: 41.5, reached: 'max' });
      renderDetail(COUNTED);
      expect(await screen.findByText('41.5 runs: every level reached')).toBeInTheDocument();
    });

    test("an action says what each check-in adds", async () => {
      answer({ total: 0, reached: null });
      const { addAction } = renderDetail({ ...COUNTED, measure: { ...COUNTED.measure, unit: 'km' } }, vi.fn(), {}, '?edit=action');
      const field = await screen.findByLabelText('Each time adds (km)');
      expect(field).toHaveValue('1');
      userEvent.clear(field);
      userEvent.type(document.getElementById('summary'), 'Long run');
      userEvent.click(screen.getByRole('button', { name: 'Save' }));
      expect(addAction).not.toHaveBeenCalled();
      userEvent.type(field, '7.5');
      userEvent.click(screen.getByRole('button', { name: 'Save' }));
      expect(addAction.mock.calls[0][1]).toMatchObject({ progress_amount: 7.5 });
    });
  });

  test('[I-04.31] an action on several weekdays names them', () => {
    renderDetail(GOAL, vi.fn(), { actions: [{ ...ACTIONS[0], weekdays: [0, 2, 4] }] });
    expect(screen.getByText('Weekly · Mon, Wed, Fri · 09:00–10:00')).toBeInTheDocument();
  });

  test('[I-04.28] an ended action says when it ended and can be renewed', async () => {
    const renewAction = vi.fn((u, id, token, ok) => ok({}));
    renderDetail(GOAL, vi.fn(), { renewAction, actions: [{ ...ACTIONS[0], end_date: '2024-05-31T00:00:00' }] });
    expect(screen.getByText('Weekly · 09:00–10:00 · Ended 05/31/2024')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Renew Call mom' }));
    expect(renewAction).toHaveBeenCalledWith('u1', 'a1', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText(/goes on from today/)).toBeInTheDocument();
  });

  test('ladder with the three targets, actions per level and 4 weeks of check-ins', async () => {
    renderDetail({ ...GOAL, reached: 'min' });
    const steps = screen.getAllByRole('listitem').filter((li) => li.parentElement.tagName === 'OL');
    expect(steps).toHaveLength(3);
    expect(within(steps[0]).getByText('once a month')).toBeInTheDocument();
    expect(within(steps[0]).getByRole('button', { name: 'Minimum reached' })).toHaveAttribute('aria-pressed', 'true');
    expect(within(steps[1]).getByRole('button', { name: 'Mark Target reached' })).toHaveAttribute('aria-pressed', 'false');
    expect(within(steps[0]).getByText('Call mom')).toBeInTheDocument();
    expect(within(steps[0]).getByText('Weekly · 09:00–10:00')).toBeInTheDocument();   // B-069: with its times
    expect(within(steps[1]).getByText('No actions at this level.')).toBeInTheDocument();
    expect(await within(steps[0]).findByRole('img', { name: /last 4 weeks \(oldest first\): 0, 0, 1, 1/ })).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe(`http://api.test/api/v1/users/u1/action-logs?from=${day(27)}&to=${day(0)}`);
  });

  test('ticking a step persists the reached level through the API callback', async () => {
    const { updateGoal } = renderDetail({ ...GOAL, reached: 'min' });
    userEvent.click(screen.getByRole('button', { name: 'Mark Stretch reached' }));
    expect(updateGoal).toHaveBeenCalledWith('u1', 'g1', { reached: 'max' }, PROFILE.token, expect.any(Function), expect.any(Function));
    act(() => updateGoal.mock.calls[0][4]({}));
    userEvent.click(screen.getByRole('button', { name: 'Minimum reached' }));
    expect(updateGoal.mock.calls[1][2]).toEqual({ reached: null });
    act(() => updateGoal.mock.calls[1][5]({ message: 'nope' }));
    expect(await screen.findByText(/nope|couldn.t update the goal/)).toBeInTheDocument();
  });

  test('deadline countdown', () => {
    const now = new Date(2024, 4, 10);
    expect(deadlineState(null, now)).toEqual({ key: 'none', days: 0 });
    expect(deadlineState('2024-05-22T00:00:00', now)).toEqual({ key: 'due_in', days: 12 });
    expect(deadlineState('2024-05-10T00:00:00', now)).toEqual({ key: 'due_today', days: 0 });
    expect(deadlineState('2024-05-07T00:00:00', now)).toEqual({ key: 'overdue', days: 3 });
    renderDetail({ ...GOAL, deadline: formatIsoDay(subDays(TODAY, -12)) });
    expect(screen.getByText('Due in 12 days')).toBeInTheDocument();
  });

  test('helpers', () => {
    expect(nextReached(null, 'mid')).toBe('mid');
    expect(nextReached('mid', 'mid')).toBe('min');
    expect(nextReached('min', 'min')).toBeNull();
    expect(weeklyDone([{ action_id: 'x', occurrence_date: day(1), status: 'done' }], 'a1')).toEqual([0, 0, 0, 0]);
    expect(weeklyDone([{ action_id: 'a1', occurrence_date: day(40), status: 'done' }], 'a1')).toEqual([0, 0, 0, 0]);
  });

  test('links back to the value and lists sub-goals', () => {
    renderDetail();
    expect(screen.getByRole('link', { name: 'Back to Family' })).toHaveAttribute('href', '/app/values/v1');
    expect(screen.getByRole('link', { name: 'Sunday lunch' })).toHaveAttribute('href', '/app/goals/g2');
  });

  test('edit goal and add sub-goal open the goal editor, one surface at a time (I-04.11)', async () => {
    const { addGoal } = renderDetail();
    userEvent.click(screen.getByRole('button', { name: 'Edit goal' }));
    expect(screen.getByDisplayValue('Weekly dinner')).toBeInTheDocument();
    expect(surfaces()).toHaveLength(1);
    userEvent.keyboard('{Escape}');
    await waitFor(() => expect(surfaces()).toHaveLength(0));
    userEvent.click(screen.getByRole('button', { name: 'Add sub-goal' }));
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'Child');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addGoal.mock.calls[0][1]).toEqual(expect.objectContaining({ title: 'Child', value_id: 'v1', parent_goal_id: 'g1' }));
  });

  test('marking achieved asks whether to cascade to sub-goals', async () => {
    const { updateGoal, reloadGoals } = renderDetail();
    userEvent.click(screen.getByRole('button', { name: 'Mark as achieved' }));
    userEvent.click(await screen.findByRole('button', { name: 'Yes, all of them' }));
    await waitFor(() => expect(updateGoal).toHaveBeenCalledWith('u1', 'g1', { achieved: true, update_children: true },
      PROFILE.token, expect.any(Function), expect.any(Function)));
    act(() => updateGoal.mock.calls[0][4]({}));
    expect(reloadGoals).toHaveBeenCalled();
  });

  test('deleting the goal goes back to the value with Undo', async () => {
    const undo = vi.fn();
    const { deleteGoal } = renderDetail();
    deleteGoal.mockImplementation((u, id, tk, ok) => ok({}, undo));
    // DS-15 (F10): Delete lives in the ⋯ menu
    userEvent.click(screen.getByRole('button', { name: /^More for/ }));
    userEvent.click(await screen.findByRole('button', { name: 'Delete goal' }));
    expect(deleteGoal).toHaveBeenCalledWith('u1', 'g1', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText('value page')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    expect(undo).toHaveBeenCalled();
  });

  test('adds an action for a level and edits or deletes one from its menu', async () => {
    const undo = vi.fn();
    const { addAction, deleteAction } = renderDetail();
    addAction.mockImplementation((u, data, tk, ok) => ok({ _id: 'new', ...data }));
    deleteAction.mockImplementation((u, id, tk, ok) => ok({}, undo));
    userEvent.click(screen.getByRole('button', { name: 'Add action for Target' }));
    expect(screen.getByDisplayValue('twice a month')).toBeInTheDocument();     // summary defaults to the target
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addAction.mock.calls[0][1]).toEqual(expect.objectContaining({ type: 'mid', goal_id: 'g1' }));
    await waitFor(() => expect(surfaces()).toHaveLength(0));
    userEvent.click(await openMenu('Call mom').findByRole('button', { name: 'Edit' }));
    expect(screen.getByDisplayValue('Call mom')).toBeInTheDocument();
    userEvent.keyboard('{Escape}');
    await waitFor(() => expect(surfaces()).toHaveLength(0));
    userEvent.click(await openMenu('Visit').findByRole('button', { name: 'Delete' }));
    expect(deleteAction).toHaveBeenCalledWith('u1', 'a2', PROFILE.token, expect.any(Function), expect.any(Function));
    userEvent.click(await screen.findByRole('button', { name: 'Undo' }));
    expect(undo).toHaveBeenCalled();
  });

  test('today\u2019s reminder can be skipped; only for actions that remind', async () => {
    notificationApi.setNotificationModeAPICall.mockImplementation((u, id, mode, tk, ok) => ok({}));
    renderDetail();
    expect(openMenu('Visit').queryByRole('button', { name: "Skip today's reminder" })).toBeNull();
    userEvent.keyboard('{Escape}');
    userEvent.click(await openMenu('Call mom').findByRole('button', { name: "Skip today's reminder" }));
    expect(notificationApi.setNotificationModeAPICall).toHaveBeenLastCalledWith('u1', 'a1', 1, PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText('No more reminders for "Call mom" today.')).toBeInTheDocument();
  });

  describe('Pause (I-04.30)', () => {
    test('until resumed, or up to a day after today; one-offs have no pause', async () => {
      const pauseAction = vi.fn((u, id, until, tk, ok) => ok({}));
      renderDetail(GOAL, vi.fn(), { pauseAction });
      expect(openMenu('Visit').queryByRole('button', { name: 'Pause' })).toBeNull();
      userEvent.keyboard('{Escape}');
      userEvent.click(await openMenu('Call mom').findByRole('button', { name: 'Pause' }));
      const dialog = await screen.findByRole('dialog', { name: 'Pause “Call mom”' });
      expect(await axeViolations(dialog)).toEqual([]);
      userEvent.click(within(dialog).getByRole('button', { name: 'Pause' }));
      expect(pauseAction).toHaveBeenLastCalledWith('u1', 'a1', null, PROFILE.token, expect.any(Function), expect.any(Function));
      expect(await screen.findByText('“Call mom” is paused.')).toBeInTheDocument();
      await waitFor(() => expect(surfaces()).toHaveLength(0));

      userEvent.click(await openMenu('Call mom').findByRole('button', { name: 'Pause' }));
      const again = await screen.findByRole('dialog', { name: 'Pause “Call mom”' });
      userEvent.click(within(again).getByLabelText('Until a date'));
      const until = within(again).getByLabelText('Due again from');
      fireEvent.change(until, { target: { value: day(0) } });
      userEvent.click(within(again).getByRole('button', { name: 'Pause' }));
      expect(within(again).getByText('Choose a day after today.')).toBeInTheDocument();
      expect(pauseAction).toHaveBeenCalledTimes(1);
      fireEvent.change(until, { target: { value: '2999-01-02' } });
      userEvent.click(within(again).getByRole('button', { name: 'Pause' }));
      expect(pauseAction.mock.calls[1][2]).toBe('2999-01-02');
    });

    test('a paused action says so and can be resumed; a failure is told', async () => {
      const resumeAction = vi.fn((u, id, tk, ok) => ok({}));
      const paused = { ...ACTIONS[0], pauses: [{ from: '2024-05-01', until: '2024-05-02' }, { from: day(3), until: '2999-01-02' }] };
      renderDetail(GOAL, vi.fn(), { resumeAction, actions: [paused] });
      expect(screen.getByText('Weekly · 09:00–10:00 · Paused until 01/02/2999')).toBeInTheDocument();
      userEvent.click(await openMenu('Call mom').findByRole('button', { name: 'Resume' }));
      expect(await screen.findByText('“Call mom” is due again from today.')).toBeInTheDocument();
      resumeAction.mockImplementation((u, id, tk, ok, fail) => fail({ status: 500 }));
      userEvent.click(await openMenu('Call mom').findByRole('button', { name: 'Resume' }));
      expect(await screen.findByText(/couldn't change the pause/)).toBeInTheDocument();
    });
  });

  test('an action moves to another target level from its menu (I-04.13)', async () => {
    const { updateAction } = renderDetail();
    updateAction.mockImplementation((u, id, data, tk, ok) => ok({}));
    const menu = openMenu('Call mom');
    expect(menu.queryByRole('button', { name: 'Move to Minimum' })).toBeNull();       // it's already there
    userEvent.click(await menu.findByRole('button', { name: 'Move to Stretch' }));
    expect(updateAction).toHaveBeenCalledWith('u1', 'a1', { type: 'max' }, PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByText('Moved "Call mom" to Stretch.')).toBeInTheDocument();
    updateAction.mockImplementation((u, id, data, tk, ok, err) => err({}));
    userEvent.click(await openMenu('Visit').findByRole('button', { name: 'Move to Target' }));
    expect(await screen.findByText("We couldn't move the action. Please try again.")).toBeInTheDocument();
  });

  test('deep links from the report open the right editor (I-02.11)', async () => {
    const { unmount } = renderDetail(GOAL, vi.fn(), {}, '?edit=targets');
    expect(await screen.findByPlaceholderText("The least you'd be happy with…")).toBeVisible();
    unmount();
    renderDetail(GOAL, vi.fn(), {}, '?edit=action&level=max');
    expect(await screen.findByDisplayValue('every week')).toBeInTheDocument();     // the stretch target text
    expect(editorFromSearch(new URLSearchParams('edit=deadline'))).toEqual({ kind: 'goal', section: 'details' });
    expect(editorFromSearch(new URLSearchParams('edit=action&level=x'))).toEqual({ kind: 'action', type: 'min' });
    expect(editorFromSearch(new URLSearchParams('edit=action&repeat=weekly'))).toEqual({ kind: 'action', type: 'min', repeatRule: 'weekly' });   // RP-04
    expect(editorFromSearch(new URLSearchParams('edit=action&repeat=hourly'))).toEqual({ kind: 'action', type: 'min' });
    expect(editorFromSearch(new URLSearchParams(''))).toBeNull();
  });

  test('no axe violations', async () => {
    const { container } = renderDetail();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(await axeViolations(container)).toEqual([]);
  });

  test('DS-23 (F10): an empty level is its name and one "Add a target" link that opens the targets', async () => {
    renderDetail({ ...GOAL, max: '' }, vi.fn(), { actions: [] });
    expect(screen.queryByRole('button', { name: 'Mark Stretch reached' })).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Add a target for Stretch' }));
    expect(await screen.findByLabelText('Stretch')).toBeVisible();
  });
});
