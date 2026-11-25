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
  ['value', 'Values', valueApi, 'values', { get: 'getValuesAPICall', add: 'addValueAPICall', update: 'updateValueAPICall', del: 'deleteValueAPICall' }],
  ['goal', 'Goals', goalApi, 'goals', { get: 'getGoalsAPICall', add: 'addGoalAPICall', update: 'updateGoalAPICall', del: 'deleteGoalAPICall' }],
  ['action', 'Actions', actionApi, 'actions', { get: 'getActionsAPICall', add: 'addActionAPICall', update: 'updateActionAPICall', del: 'deleteActionAPICall' }],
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
    expect(api[fns.update]).toHaveBeenCalledWith('u1', '1', 'tok', { weight: 9 }, expect.any(Function), expect.any(Function));
    expect(result.current[key].find((i) => i._id === '1').weight).toBe(9);
  });

  test(`delete${Single} removes the item`, () => {
    api[fns.get].mockImplementation((u, t, ok) => ok([...items]));
    api[fns.del].mockImplementation((u, id, t, ok) => ok({ _id: id }));
    const { result } = setup();
    act(() => result.current[`get${plural}`]('u1', 'tok', vi.fn(), vi.fn()));
    act(() => result.current[`delete${Single}`]('u1', '1', 'tok', vi.fn(), vi.fn()));
    expect(result.current[key].map((i) => i._id)).toEqual(['2']);
  });

  test('errors are forwarded and state is untouched', () => {
    for (const fn of Object.values(fns)) {
      api[fn].mockImplementation((...args) => args[args.length - 1]({ message: 'boom' }));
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

describe('ScrollContext', () => {
  const setupScroll = () => renderHook(() => useScroll(), { wrapper: ({ children }) => <ScrollProvider>{children}</ScrollProvider> });

  test('scrollToElement scrolls and remembers the element', () => {
    const el = document.createElement('section');
    el.id = 'about';
    document.body.appendChild(el);
    const { result } = setupScroll();
    act(() => result.current.scrollToElement('about'));
    expect(el.scrollIntoView).toHaveBeenCalledWith({ behavior: 'smooth', block: 'end' });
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
          <nav id="navbar"><span className="scrollto" data-hash="about">About</span></nav>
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
