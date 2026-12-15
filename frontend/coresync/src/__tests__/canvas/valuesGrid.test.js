import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ValuesGrid, { moveId } from '../../canvas/ValuesGrid';
import { sortValues } from '../../context/CanvasContext';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const HEALTH = { ...VALUE, _id: 'v2', title: 'Health and a very long title that wraps over more than two lines', weight: 2, color: '#00aa00' };

function renderGrid(props = {}) {
  const all = { values: [VALUE, HEALTH], goals: [GOAL, { ...GOAL, _id: 'g2' }], updateValue: vi.fn(), deleteValue: vi.fn(),
    reorderValues: vi.fn(), onAddValue: vi.fn(), ...props };
  const utils = render(<MemoryRouter><FeedbackProvider><ValuesGrid {...all} /></FeedbackProvider></MemoryRouter>);
  return { ...utils, props: all };
}

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  fetch.mockReturnValue(jsonResponse({ values: { v1: { expected: 7, done: 5, skipped: 1 } } }));
});

describe('ValuesGrid (I-04.07)', () => {
  test('one card per value with importance, goals and this week\'s follow-through', async () => {
    renderGrid();
    const cards = screen.getAllByRole('listitem');
    expect(cards).toHaveLength(2);
    const family = within(cards[0]);
    expect(family.getByRole('link', { name: 'Family' })).toHaveAttribute('href', '/app/values/v1');
    expect(family.getByRole('img', { name: 'Importance 4 of 5' })).toBeInTheDocument();
    expect(family.getByText('2 goals')).toBeInTheDocument();
    expect(await family.findByText(/This week: 5 of 7 done \(71\s?%\)/)).toBeInTheDocument();
    expect(within(cards[1]).getByText('Nothing planned this week')).toBeInTheDocument();
    expect(within(cards[1]).getByRole('heading', { level: 2 })).toHaveAttribute('title', HEALTH.title);
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/users/u1/follow-through?days=7');
  });

  test('the ⋯ menu is a visible button and offers open, edit and delete', async () => {
    const { props } = renderGrid();
    const menu = screen.getByRole('button', { name: 'Actions for Family' });
    expect(menu).toBeVisible();
    userEvent.click(menu);
    expect(await screen.findByRole('button', { name: 'Edit value' })).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Delete value' }));
    expect(props.deleteValue).toHaveBeenCalledWith('u1', 'v1', PROFILE.token, expect.any(Function), expect.any(Function));
    props.deleteValue.mock.calls[0][3]({}, vi.fn());
    expect(await screen.findByRole('button', { name: 'Undo' })).toBeInTheDocument();
  });

  test('edit opens the value editor', async () => {
    renderGrid();
    userEvent.click(screen.getByRole('button', { name: 'Actions for Family' }));
    userEvent.click(await screen.findByRole('button', { name: 'Edit value' }));
    expect(await screen.findByRole('dialog')).toBeInTheDocument();
  });

  test('empty state offers a primary "Add a value" button', () => {
    const { props } = renderGrid({ values: [], goals: [] });
    expect(screen.getByText(/You have no values yet/)).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Add a value' }));
    expect(props.onAddValue).toHaveBeenCalled();
    expect(fetch).not.toHaveBeenCalled();
  });

  test('no axe violations', async () => {
    const { container } = renderGrid();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(await axeViolations(container)).toEqual([]);
  });

  test('Move up / down reorders through the menu and announces the new position (I-04.10)', async () => {
    const { props: { reorderValues } } = renderGrid();
    reorderValues.mockImplementation((u, ids, tk, ok) => ok([]));
    const family = within(screen.getAllByRole('listitem')[0]);
    userEvent.click(family.getByRole('button', { name: 'Actions for Family' }));
    expect(family.queryByRole('button', { name: 'Move up' })).toBeNull();          // already first
    userEvent.click(await family.findByRole('button', { name: 'Move down' }));
    expect(reorderValues).toHaveBeenCalledWith('u1', ['v2', 'v1'], PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.getByRole('status')).toHaveTextContent('Moved Family to position 2 of 2.');
  });

  // jsdom has no PointerEvent: a MouseEvent with a pointerId carries the coordinates and button.
  beforeAll(() => {
    if (!window.PointerEvent) {
      window.PointerEvent = class PointerEvent extends MouseEvent {
        constructor(type, init = {}) { super(type, init); this.pointerId = init.pointerId ?? 1; }
      };
    }
  });

  test('[B-115] dragging a card by its handle moves it (mouse, touch, pen alike); a failed save shows an error', async () => {
    const { props: { reorderValues } } = renderGrid();
    reorderValues.mockImplementation((u, ids, tk, ok, err) => err({}));
    const cards = screen.getAllByRole('listitem');
    // jsdom has no layout: stack the cards 200 px apart.
    cards.forEach((card, i) => { card.getBoundingClientRect = () => ({ left: 0, right: 300, top: i * 200, bottom: i * 200 + 150, width: 300, height: 150 }); });
    const handle = screen.getByRole('button', { name: `Reorder ${cards[1].querySelector('h2').textContent}` });
    expect(handle).toHaveAttribute('aria-describedby', 'values-drag-help');
    fireEvent.pointerDown(handle, { button: 0, pointerId: 1, clientX: 10, clientY: 210 });
    // One move onto the first card (the fake rects don't follow the live reorder, so a second move would re-hit it).
    fireEvent.pointerMove(handle, { pointerId: 1, clientX: 10, clientY: 60 });
    fireEvent.pointerUp(handle, { pointerId: 1, clientX: 10, clientY: 60 });
    expect(reorderValues.mock.calls[0][1]).toEqual(['v2', 'v1']);
    await waitFor(() => expect(screen.getByText("We couldn't save the new order. Please try again.")).toBeInTheDocument());
  });

  test('[B-115] a press without moving is not a drag; the arrow keys on the handle move one place', () => {
    const { props: { reorderValues } } = renderGrid();
    const handles = screen.getAllByRole('button', { name: /^Reorder / });
    fireEvent.pointerDown(handles[0], { button: 0, pointerId: 1, clientX: 10, clientY: 10 });
    fireEvent.pointerUp(handles[0], { pointerId: 1, clientX: 11, clientY: 11 });
    expect(reorderValues).not.toHaveBeenCalled();
    fireEvent.keyDown(handles[0], { key: 'ArrowDown' });
    expect(reorderValues.mock.calls[0][1]).toEqual(['v2', 'v1']);
    fireEvent.keyDown(handles[0], { key: 'ArrowUp' });   // already first: nothing
    expect(reorderValues).toHaveBeenCalledTimes(1);
  });

  test('order helpers: position first, then importance', () => {
    expect(moveId(['a', 'b', 'c'], 0, 2)).toEqual(['b', 'c', 'a']);
    expect(moveId(['a', 'b', 'c'], 2, -5)).toEqual(['c', 'a', 'b']);
    expect(sortValues([{ _id: 'x', weight: 5, title: 'X' }, { _id: 'y', weight: 1, position: 0, title: 'Y' },
      { _id: 'z', weight: 1, position: 1, title: 'Z' }]).map((v) => v._id)).toEqual(['y', 'z', 'x']);
  });
});

test('[B-011] the open card menu is lifted above the neighbouring cards', () => {
  renderGrid();
  const toggle = screen.getByRole('button', { name: 'Actions for Family' });
  const wrapper = toggle.parentElement;
  expect(wrapper.className).not.toMatch(/menuOpen/);
  userEvent.click(toggle);
  expect(wrapper.className).toMatch(/menuOpen/);
  userEvent.click(toggle);
  expect(wrapper.className).not.toMatch(/menuOpen/);
});

test('canvas_map flag off (I-14.09) hides the map link; on or unknown shows it', () => {
  const { unmount } = renderGrid();
  expect(screen.getByRole('link', { name: 'Map' })).toHaveAttribute('href', '/app/map');
  unmount();
  useAuth.mockReturnValue({ profile: PROFILE, entitlements: { flags: { canvas_map: false } } });
  renderGrid();
  expect(screen.queryByRole('link', { name: 'Map' })).toBeNull();
});
