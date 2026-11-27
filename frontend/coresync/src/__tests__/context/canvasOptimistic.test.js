import { act, renderHook } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import * as valueApi from '../../util/api/value.api';
import * as goalApi from '../../util/api/goal.api';
import * as actionApi from '../../util/api/action.api';

vi.mock('../../util/api/value.api');
vi.mock('../../util/api/goal.api');
vi.mock('../../util/api/action.api');

const setup = () => renderHook(() => useCanvas(), { wrapper: ({ children }) => <CanvasProvider>{children}</CanvasProvider> });

/** An API mock that answers later, so the test can look at the optimistic state first. */
function deferred(api, name) {
  const calls = [];
  api[name].mockImplementation((...args) => { calls.push(args); });
  return {
    ok: (response) => act(() => calls.shift().at(-2)(response)),
    fail: (error = { message: 'offline' }) => act(() => calls.shift().at(-1)(error)),
  };
}

beforeEach(() => {
  vi.resetAllMocks();
  valueApi.getValuesAPICall.mockImplementation((u, t, ok) => ok([
    { _id: 'v1', title: 'Family', weight: 4, position: 0 }, { _id: 'v2', title: 'Health', weight: 2, position: 1 },
  ]));
  goalApi.getGoalsAPICall.mockImplementation((u, t, ok) => ok([
    { _id: 'g1', value_id: 'v1', title: 'Dinner' }, { _id: 'g2', value_id: 'v1', parent_goal_id: 'g1', title: 'Sub' },
  ]));
  actionApi.getActionsAPICall.mockImplementation((u, t, ok) => ok([{ _id: 'a1', goal_id: 'g2', value_id: 'v1', summary: 'Call' }]));
});

function load() {
  const view = setup();
  expect(view.result.current.loaded).toEqual({ values: false, goals: false, actions: false });
  act(() => {
    view.result.current.getValues('u1', 't', () => {}, () => {});
    view.result.current.getGoals('u1', 't', () => {}, () => {});
    view.result.current.getActions('u1', 't', () => {}, () => {});
  });
  expect(view.result.current.loaded).toEqual({ values: true, goals: true, actions: true });
  return view;
}

describe('optimistic changes with rollback on network failure (I-04.16)', () => {
  test('an update shows at once, takes the server answer, and rolls back on failure', () => {
    const { result } = load();
    const api = deferred(valueApi, 'updateValueAPICall');
    const err = vi.fn();
    act(() => result.current.updateValue('u1', 'v2', { title: 'Wellbeing' }, 't', vi.fn(), err));
    expect(result.current.values[1].title).toBe('Wellbeing');
    api.fail();
    expect(result.current.values[1].title).toBe('Health');
    expect(err).toHaveBeenCalledWith({ message: 'offline' });
    act(() => result.current.updateValue('u1', 'v2', { title: 'Wellbeing' }, 't', vi.fn(), err));
    api.ok({ _id: 'v2', title: 'Wellbeing (server)', weight: 2, position: 1 });
    expect(result.current.values[1].title).toBe('Wellbeing (server)');
  });

  test('a create appears as pending, becomes the server item, or disappears on failure', () => {
    const { result } = load();
    const api = deferred(actionApi, 'addActionAPICall');
    act(() => result.current.addAction('u1', { summary: 'Walk', goal_id: 'g1' }, 't', vi.fn(), vi.fn()));
    const pending = result.current.actions.find((a) => a.summary === 'Walk');
    expect(pending.pending).toBe(true);
    api.fail();
    expect(result.current.actions.some((a) => a.summary === 'Walk')).toBe(false);
    act(() => result.current.addAction('u1', { summary: 'Walk', goal_id: 'g1' }, 't', vi.fn(), vi.fn()));
    api.ok({ _id: 'a9', summary: 'Walk', goal_id: 'g1' });
    expect(result.current.actions.find((a) => a.summary === 'Walk')).toEqual({ _id: 'a9', summary: 'Walk', goal_id: 'g1' });
  });

  test('a goal delete removes its sub-goals and actions at once and brings them back on failure', () => {
    const { result } = load();
    const api = deferred(goalApi, 'archiveGoalAPICall');
    act(() => result.current.deleteGoal('u1', 'g1', 't', vi.fn(), vi.fn()));
    expect(result.current.goals).toEqual([]);
    expect(result.current.actions).toEqual([]);
    api.fail();
    expect(result.current.goals.map((g) => g._id).sort()).toEqual(['g1', 'g2']);
    expect(result.current.actions.map((a) => a._id)).toEqual(['a1']);
  });

  test('a value delete rolls back in order; a goal update never sends the cascade flag into state', () => {
    const { result } = load();
    const values = deferred(valueApi, 'archiveValueAPICall');
    act(() => result.current.deleteValue('u1', 'v1', 't', vi.fn(), vi.fn()));
    expect(result.current.values.map((v) => v._id)).toEqual(['v2']);
    values.fail();
    expect(result.current.values.map((v) => v._id)).toEqual(['v1', 'v2']);
    expect(result.current.goals).toHaveLength(2);
    const goals = deferred(goalApi, 'updateGoalAPICall');
    act(() => result.current.updateGoal('u1', 'g1', { achieved: true, update_children: true }, 't', vi.fn(), vi.fn()));
    expect(result.current.goals[0]).toEqual({ _id: 'g1', value_id: 'v1', title: 'Dinner', achieved: true });
    goals.fail();
    expect(result.current.goals[0].achieved).toBeUndefined();
  });
});
