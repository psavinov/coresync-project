import { act, render, renderHook } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import { ScrollProvider, useScroll } from '../../context/ScrollContext';
import ScrollHandler from '../../util/ScrollHandler';
import * as valueApi from '../../util/api/value.api';
import * as goalApi from '../../util/api/goal.api';
import * as actionApi from '../../util/api/action.api';

vi.mock('../../util/api/value.api');
vi.mock('../../util/api/goal.api');
vi.mock('../../util/api/action.api');

const setup = () => renderHook(() => useCanvas(), { wrapper: ({ children }) => <CanvasProvider>{children}</CanvasProvider> });

beforeEach(() => vi.resetAllMocks());

const ENTITIES = [
  ['value', 'Values', valueApi, 'values', { get: 'getValuesAPICall', add: 'addValueAPICall', update: 'updateValueAPICall', del: 'archiveValueAPICall' }],
  ['goal', 'Goals', goalApi, 'goals', { get: 'getGoalsAPICall', add: 'addGoalAPICall', update: 'updateGoalAPICall', del: 'archiveGoalAPICall' }],
  ['action', 'Actions', actionApi, 'actions', { get: 'getActionsAPICall', add: 'addActionAPICall', update: 'updateActionAPICall', del: 'archiveActionAPICall' }],
];

describe.each(ENTITIES)('CanvasContext %s CRUD', (entity, plural, api, key, fns) => {
  const Single = entity[0].toUpperCase() + entity.slice(1);
  const items = [{ _id: '1', weight: 1 }, { _id: '2', weight: 5 }];

  test(`get${plural} loads state`, () => {
    api[fns.get].mockImplementation((u, t, ok) => ok([...items]));
    const { result } = setup();
    const ok = vi.fn();
    act(() => result.current[`get${plural}`]('u1', 'tok', ok, vi.fn()));
    expect(api[fns.get]).toHaveBeenCalledWith('u1', 'tok', expect.any(Function), expect.any(Function));
    expect(result.current[key].map((i) => i._id).sort()).toEqual(['1', '2']);
    expect(ok).toHaveBeenCalled();
  });

  test(`add${Single} appends`, () => {
    api[fns.get].mockImplementation((u, t, ok) => ok([...items]));
    api[fns.add].mockImplementation((u, data, t, ok) => ok({ _id: '3', ...data }));
    const { result } = setup();
    act(() => result.current[`get${plural}`]('u1', 'tok', vi.fn(), vi.fn()));
    act(() => result.current[`add${Single}`]('u1', { weight: 3 }, 'tok', vi.fn(), vi.fn()));
    expect(api[fns.add]).toHaveBeenCalledWith('u1', { weight: 3 }, 'tok', expect.any(Function), expect.any(Function));
    expect(result.current[key]).toHaveLength(3);
  });

  test(`update${Single} replaces the item (note: API arg order is token before payload)`, () => {
    api[fns.get].mockImplementation((u, t, ok) => ok([...items]));
    api[fns.update].mockImplementation((u, id, t, data, ok) => ok({ _id: id, ...data }));
    const { result } = setup();
    act(() => result.current[`get${plural}`]('u1', 'tok', vi.fn(), vi.fn()));
    act(() => result.current[`update${Single}`]('u1', '1', { weight: 9 }, 'tok', vi.fn(), vi.fn()));
    expect(api[fns.update]).toHaveBeenCalledWith('u1', '1', 'tok', { weight: 9 }, expect.any(Function), expect.any(Function),
      { ifMatch: '"0"' });   // I-15.06
    expect(result.current[key].find((i) => i._id === '1').weight).toBe(9);
  });

  test(`delete${Single} archives (soft delete, I-04.06) and removes the item`, () => {
    api[fns.get].mockImplementation((u, t, ok) => ok([...items]));
    api[fns.del].mockImplementation((u, id, t, ok) => ok({ _id: id }));
    const { result } = setup();
    act(() => result.current[`get${plural}`]('u1', 'tok', vi.fn(), vi.fn()));
    act(() => result.current[`delete${Single}`]('u1', '1', 'tok', vi.fn(), vi.fn()));
    expect(result.current[key].map((i) => i._id)).toEqual(['2']);
  });

  test('errors are forwarded and state is untouched', () => {
    for (const fn of Object.values(fns)) {
      api[fn].mockImplementation((...args) => args.filter((a) => typeof a === 'function').at(-1)({ message: 'boom' }));
    }
    const { result } = setup();
    const err = vi.fn();
    act(() => result.current[`get${plural}`]('u1', 't', vi.fn(), err));
    act(() => result.current[`add${Single}`]('u1', {}, 't', vi.fn(), err));
    act(() => result.current[`update${Single}`]('u1', '1', {}, 't', vi.fn(), err));
    act(() => result.current[`delete${Single}`]('u1', '1', 't', vi.fn(), err));
    expect(err).toHaveBeenCalledTimes(4);
    expect(result.current[key]).toEqual([]);
  });
});

test('getValues sorts by weight, highest first', () => {
  valueApi.getValuesAPICall.mockImplementation((u, t, ok) => ok([{ _id: 'a', weight: 1 }, { _id: 'b', weight: 5 }, { _id: 'c', weight: 3 }]));
  const { result } = setup();
  act(() => result.current.getValues('u1', 't', vi.fn(), vi.fn()));
  expect(result.current.values.map((v) => v._id)).toEqual(['b', 'c', 'a']);
});

test('[FE-14] addValue keeps values sorted by weight', () => {
  valueApi.getValuesAPICall.mockImplementation((u, t, ok) => ok([{ _id: 'a', weight: 2 }]));
  valueApi.addValueAPICall.mockImplementation((u, d, t, ok) => ok({ _id: 'b', weight: 5 }));
  const { result } = setup();
  act(() => result.current.getValues('u1', 't', vi.fn(), vi.fn()));
  act(() => result.current.addValue('u1', {}, 't', vi.fn(), vi.fn()));
  expect(result.current.values.map((v) => v._id)).toEqual(['b', 'a']);
});

describe('soft delete cascade and undo (I-04.06)', () => {
  const load = (result) => {
    valueApi.getValuesAPICall.mockImplementation((u, t, ok) => ok([{ _id: 'v1', weight: 3 }, { _id: 'v2', weight: 1 }]));
    goalApi.getGoalsAPICall.mockImplementation((u, t, ok) => ok([
      { _id: 'g1', value_id: 'v1' }, { _id: 'g2', value_id: 'v1', parent_goal_id: 'g1' }, { _id: 'g3', value_id: 'v2' },
    ]));
    actionApi.getActionsAPICall.mockImplementation((u, t, ok) => ok([
      { _id: 'a1', goal_id: 'g1', value_id: 'v1' }, { _id: 'a2', goal_id: 'g2', value_id: 'v1' }, { _id: 'a3', goal_id: 'g3', value_id: 'v2' },
    ]));
    act(() => { result.current.getValues('u1', 't', vi.fn(), vi.fn()); result.current.getGoals('u1', 't', vi.fn(), vi.fn()); result.current.getActions('u1', 't', vi.fn(), vi.fn()); });
  };
  const ids = (list) => list.map((item) => item._id).sort();

  test('deleting a value removes its goals and actions; undo restores and reloads', () => {
    const { result } = setup();
    load(result);
    valueApi.archiveValueAPICall.mockImplementation((u, id, t, ok) => ok({ _id: id }));
    valueApi.restoreValueAPICall.mockImplementation((u, id, t, ok) => ok({ _id: id }));
    let undo;
    act(() => result.current.deleteValue('u1', 'v1', 't', (r, u) => { undo = u; }, vi.fn()));
    expect(ids(result.current.values)).toEqual(['v2']);
    expect(ids(result.current.goals)).toEqual(['g3']);
    expect(ids(result.current.actions)).toEqual(['a3']);
    const done = vi.fn();
    act(() => undo(done));
    expect(valueApi.restoreValueAPICall).toHaveBeenCalledWith('u1', 'v1', 't', expect.any(Function), expect.any(Function));
    expect(ids(result.current.goals)).toEqual(['g1', 'g2', 'g3']);
    expect(ids(result.current.actions)).toEqual(['a1', 'a2', 'a3']);
    expect(done).toHaveBeenCalled();
  });

  test('deleting a goal removes its child goals and their actions', () => {
    const { result } = setup();
    load(result);
    goalApi.archiveGoalAPICall.mockImplementation((u, id, t, ok) => ok({ _id: id }));
    act(() => result.current.deleteGoal('u1', 'g1', 't', vi.fn(), vi.fn()));
    expect(ids(result.current.goals)).toEqual(['g3']);
    expect(ids(result.current.actions)).toEqual(['a3']);
  });

  test('a failed undo reports the error', () => {
    const { result } = setup();
    load(result);
    actionApi.archiveActionAPICall.mockImplementation((u, id, t, ok) => ok({ _id: id }));
    actionApi.restoreActionAPICall.mockImplementation((u, id, t, ok, err) => err({ message: 'goal archived' }));
    let undo;
    act(() => result.current.deleteAction('u1', 'a1', 't', (r, u) => { undo = u; }, vi.fn()));
    const onError = vi.fn();
    act(() => undo(vi.fn(), onError));
    expect(onError).toHaveBeenCalledWith({ message: 'goal archived' });
  });
});

describe('ScrollContext', () => {
  const setupScroll = () => renderHook(() => useScroll(), { wrapper: ({ children }) => <ScrollProvider>{children}</ScrollProvider> });

  test('scrollToElement scrolls and remembers the element', () => {
    const el = document.createElement('section');
    el.id = 'about';
    document.body.appendChild(el);
    const { result } = setupScroll();
    act(() => result.current.scrollToElement('about'));
    expect(el.scrollIntoView).toHaveBeenCalledWith({ behavior: 'smooth', block: 'start' });   // B-002: the section's top
    expect(result.current.scrollRef).toBe(el);
    el.remove();
  });

  test('scrollToElement ignores unknown ids', () => {
    const { result } = setupScroll();
    act(() => result.current.scrollToElement('missing'));
    expect(result.current.scrollRef).toBeNull();
  });

  test('targetRef can be set', () => {
    const { result } = setupScroll();
    act(() => result.current.setTargetRef('main'));
    expect(result.current.targetRef).toBe('main');
  });
});

describe('ScrollHandler', () => {
  function Probe({ onRef }) {
    const { scrollRef } = useScroll();
    onRef(scrollRef);
    return null;
  }

  test('tracks the section under the scroll position', () => {
    const refs = [];
    render(
      <ScrollProvider>
        <ScrollHandler>
          <nav id="navbar"><span className="cs-section-link" data-hash="about">About</span></nav>
          <section id="about">About</section>
          <Probe onRef={(r) => refs.push(r)} />
        </ScrollHandler>
      </ScrollProvider>
    );
    const section = document.getElementById('about');
    Object.defineProperty(section, 'offsetTop', { value: 100, configurable: true });
    Object.defineProperty(section, 'offsetHeight', { value: 500, configurable: true });
    window.scrollY = 50;
    act(() => { window.dispatchEvent(new Event('scroll')); });
    expect(refs[refs.length - 1]).toBe(section);
  });
});
