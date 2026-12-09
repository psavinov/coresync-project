import { act, renderHook } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import * as valueApi from '../../util/api/value.api';
import * as goalApi from '../../util/api/goal.api';
import * as actionApi from '../../util/api/action.api';

vi.mock('../../util/api/value.api');
vi.mock('../../util/api/goal.api');
vi.mock('../../util/api/action.api');

const confirmMock = vi.fn();
vi.mock('../../components/feedback/FeedbackProvider', () => ({ useConfirm: () => confirmMock }));

const setup = () => renderHook(() => useCanvas(), { wrapper: ({ children }) => <CanvasProvider>{children}</CanvasProvider> });

/** An API mock that answers later, so the test can look at the optimistic state first. */
function deferred(api, name) {
  const calls = [];
  api[name].mockImplementation((...args) => { calls.push(args); });
  const callbacks = (args) => args.filter((a) => typeof a === 'function').slice(-2);   // [ok, fail]; options may follow
  return {
    calls,
    ok: (response) => act(() => callbacks(calls.shift())[0](response)),
    fail: (error = { message: 'offline' }) => act(() => callbacks(calls.shift())[1](error)),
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

describe('If-Match on updates (I-15.06)', () => {
  test('updates send the loaded version; a 412 rolls back and offers to reload', async () => {
    const { result } = load();
    const api = deferred(goalApi, 'updateGoalAPICall');
    act(() => result.current.updateGoal('u1', 'g1', { title: 'Lunch' }, 't', vi.fn(), vi.fn()));
    expect(api.calls[0].at(-1)).toEqual({ ifMatch: '"0"' });              // loaded without a version = 0
    api.ok({ _id: 'g1', value_id: 'v1', title: 'Lunch', version: 1 });

    confirmMock.mockResolvedValue(true);
    const err = vi.fn();
    act(() => result.current.updateGoal('u1', 'g1', { title: 'Brunch' }, 't', vi.fn(), err));
    expect(api.calls[0].at(-1)).toEqual({ ifMatch: '"1"' });
    goalApi.getGoalsAPICall.mockClear();
    const conflict = { status: 412, code: 'PRECONDITION_FAILED', message: 'changed' };
    api.fail(conflict);
    expect(result.current.goals[0].title).toBe('Lunch');
    expect(err).toHaveBeenCalledWith(conflict);
    await vi.waitFor(() => expect(goalApi.getGoalsAPICall).toHaveBeenCalled());
    expect(confirmMock).toHaveBeenCalledWith(expect.objectContaining({ confirmLabel: expect.any(String) }));
  });

  test('a second edit while the first is in flight goes without If-Match (no false conflict)', () => {
    const { result } = load();
    const api = deferred(valueApi, 'updateValueAPICall');
    act(() => result.current.updateValue('u1', 'v1', { weight: 5 }, 't', vi.fn(), vi.fn()));
    act(() => result.current.updateValue('u1', 'v1', { weight: 6 }, 't', vi.fn(), vi.fn()));
    expect(api.calls.map((c) => c.at(-1))).toEqual([{ ifMatch: '"0"' }, { ifMatch: undefined }]);
    api.ok({ _id: 'v1', title: 'Family', weight: 5, position: 0, version: 1 });
    api.ok({ _id: 'v1', title: 'Family', weight: 6, position: 0, version: 2 });
    act(() => result.current.updateValue('u1', 'v1', { weight: 7 }, 't', vi.fn(), vi.fn()));
    expect(api.calls[0].at(-1)).toEqual({ ifMatch: '"2"' });
  });

  test('other failures do not ask to reload', () => {
    const { result } = load();
    const api = deferred(actionApi, 'updateActionAPICall');
    act(() => result.current.updateAction('u1', 'a1', { summary: 'Text' }, 't', vi.fn(), vi.fn()));
    api.fail();
    expect(confirmMock).not.toHaveBeenCalled();
  });
});

describe('first loads (characterization, SI-038)', () => {
  test('values come back sorted, every list passes the response on; a failed load still counts as loaded', () => {
    valueApi.getValuesAPICall.mockImplementation((u, t, ok) => ok([
      { _id: 'v2', title: 'Health', weight: 2, position: 1 }, { _id: 'v1', title: 'Family', weight: 4, position: 0 },
    ]));
    goalApi.getGoalsAPICall.mockImplementation((u, t, ok, fail) => fail({ message: 'offline' }));
    const view = setup();
    const okValues = vi.fn();
    const failGoals = vi.fn();
    act(() => {
      view.result.current.getValues('u1', 't', okValues, vi.fn());
      view.result.current.getGoals('u1', 't', vi.fn(), failGoals);
    });
    expect(view.result.current.values.map((v) => v._id)).toEqual(['v1', 'v2']);
    expect(okValues.mock.calls[0][0].map((v) => v._id)).toEqual(['v2', 'v1']);   // the raw response
    expect(failGoals).toHaveBeenCalledWith({ message: 'offline' });
    expect(view.result.current.goals).toEqual([]);
    expect(view.result.current.loaded).toEqual({ values: true, goals: true, actions: false });
    expect(valueApi.getValuesAPICall.mock.calls[0].slice(0, 2)).toEqual(['u1', 't']);
  });

  test('the loaders keep their identity across renders (callers list them as effect dependencies)', () => {
    const view = setup();
    const first = view.result.current;
    act(() => first.getValues('u1', 't', () => {}, () => {}));
    const { getValues, getGoals, getActions } = view.result.current;
    expect(getValues).toBe(first.getValues);
    expect(getGoals).toBe(first.getGoals);
    expect(getActions).toBe(first.getActions);
  });
});
