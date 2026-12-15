import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import GoalTree, { goalStatus, reorderWithHidden } from '../../canvas/GoalTree';
import { ACTION, GOAL, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

const GOALS = [
  { ...GOAL, _id: 'g1', title: 'Weekly dinner', deadline: null },
  { ...GOAL, _id: 'g2', title: 'Plan the menu', parent_goal_id: 'g1', deadline: '2020-01-01T00:00:00' },
  { ...GOAL, _id: 'g3', title: 'Buy groceries', parent_goal_id: 'g2', achieved: true },
  { ...GOAL, _id: 'g4', title: 'Call grandma', achieved: true },
];

function renderTree(props = {}) {
  const all = { value: VALUE, goals: GOALS, actions: [ACTION, { ...ACTION, _id: 'a2' }], onAddGoal: vi.fn(), ...props };
  const utils = render(<MemoryRouter><GoalTree {...all} /></MemoryRouter>);
  return { ...utils, props: all };
}

describe('GoalTree (I-04.08)', () => {
  test('nested goals with links, action counts and status chips', () => {
    renderTree();
    expect(screen.getByRole('heading', { level: 1, name: 'Family' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Weekly dinner' })).toHaveAttribute('href', '/app/goals/g1');
    const dinner = screen.getByRole('link', { name: 'Weekly dinner' }).closest('li');
    expect(within(dinner.firstChild).getByText('2 actions')).toBeInTheDocument();
    expect(within(dinner.firstChild).getByText('On track')).toBeInTheDocument();
    const menu = screen.getByRole('link', { name: 'Plan the menu' }).closest('li');
    expect(within(menu.firstChild).getByText('Overdue')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Buy groceries' }).closest('div')).toHaveTextContent('Achieved');
  });

  test('keyboard can expand and collapse every node', () => {
    renderTree();
    const toggle = screen.getByRole('button', { name: 'Hide sub-goals of Weekly dinner' });
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    toggle.focus();
    userEvent.keyboard('{Enter}');
    expect(screen.queryByRole('link', { name: 'Plan the menu' })).toBeNull();
    const reopen = screen.getByRole('button', { name: 'Show sub-goals of Weekly dinner' });
    expect(reopen).toHaveAttribute('aria-expanded', 'false');
    reopen.focus();
    userEvent.keyboard(' ');
    expect(screen.getByRole('link', { name: 'Plan the menu' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Hide sub-goals of Plan the menu' })).toHaveAttribute('aria-controls', 'goal-children-g2');
    userEvent.click(screen.getByRole('button', { name: 'Collapse all' }));
    expect(screen.queryByRole('link', { name: 'Plan the menu' })).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Expand all' }));
    expect(screen.getByRole('link', { name: 'Buy groceries' })).toBeInTheDocument();
  });

  test('hide achieved filters the whole tree', () => {
    renderTree();
    userEvent.click(screen.getByLabelText('Hide achieved goals'));
    expect(screen.queryByRole('link', { name: 'Call grandma' })).toBeNull();
    expect(screen.queryByRole('link', { name: 'Buy groceries' })).toBeNull();
    expect(screen.getByRole('link', { name: 'Plan the menu' })).toBeInTheDocument();
  });

  test('empty, all hidden and "Add a goal"', () => {
    const { props, unmount } = renderTree({ goals: [] });
    expect(screen.getByText('No goals here yet. Create your first one!')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Add a goal' }));
    expect(props.onAddGoal).toHaveBeenCalled();
    unmount();
    renderTree({ goals: [GOALS[3]] });
    userEvent.click(screen.getByLabelText('Hide achieved goals'));
    expect(screen.getByText('All goals here are achieved.')).toBeInTheDocument();
  });

  test('status helper and axe', async () => {
    expect(goalStatus({ achieved: true })).toBe('achieved');
    expect(goalStatus({ deadline: '2024-05-09' }, new Date(2024, 4, 10))).toBe('overdue');
    expect(goalStatus({ deadline: '2024-05-10' }, new Date(2024, 4, 10, 18))).toBe('on_track');
    expect(goalStatus({}, new Date())).toBe('on_track');
    const { container } = renderTree();
    expect(await axeViolations(container)).toEqual([]);
  });
  test('[B-006] the header (title, count, add) is apart from the goals card', () => {
    const { container } = renderTree();
    const header = container.querySelector('.header');
    const card = container.querySelector('.card');
    expect(header).toContainElement(screen.getByRole('heading', { level: 1 }));
    expect(header).toContainElement(screen.getByRole('button', { name: /Add a goal/ }));
    expect(header).toHaveTextContent(/\d+ goals?/);
    expect(card).toContainElement(screen.getByLabelText('Hide achieved goals'));
    expect(card.querySelector('ul')).not.toBeNull();
    expect(header.contains(card)).toBe(false);
  });
});

describe('[B-115] reordering goals', () => {
  const SIBLINGS = [
    { ...GOAL, _id: 'a', title: 'Alpha', position: 1, deadline: null },
    { ...GOAL, _id: 'b', title: 'Beta', position: 0, deadline: null },
    { ...GOAL, _id: 'c', title: 'Gamma', position: 2, achieved: true, deadline: null },
    { ...GOAL, _id: 'k1', title: 'Kid one', parent_goal_id: 'a', position: 0, deadline: null },
    { ...GOAL, _id: 'k2', title: 'Kid two', parent_goal_id: 'a', position: 1, deadline: null },
  ];

  test('siblings follow their positions; each has a grip handle left of its name', () => {
    renderTree({ goals: SIBLINGS, reorderGoals: vi.fn() });
    const titles = screen.getAllByRole('link').filter((a) => a.getAttribute('href').startsWith('/app/goals/')).map((a) => a.textContent);
    expect(titles).toEqual(['Beta', 'Alpha', 'Kid one', 'Kid two', 'Gamma']);
    const row = screen.getByRole('link', { name: 'Alpha' }).parentElement;
    expect(row.firstElementChild).toBe(screen.getByRole('button', { name: 'Reorder Alpha' }));
    expect(screen.getByRole('button', { name: 'Reorder Alpha' })).toHaveAttribute('aria-describedby', 'goals-drag-help');
  });

  test('arrow keys move a goal among its siblings; the API gets the whole group, hidden achieved goals in place', () => {
    const reorderGoals = vi.fn();
    renderTree({ goals: SIBLINGS, reorderGoals });
    userEvent.click(screen.getByRole('checkbox', { name: /Hide achieved/ }));
    fireEvent.keyDown(screen.getByRole('button', { name: 'Reorder Alpha' }), { key: 'ArrowUp' });
    expect(reorderGoals.mock.calls[0][1]).toEqual({ valueId: VALUE._id, parentId: null, ids: ['a', 'b', 'c'] });
    fireEvent.keyDown(screen.getByRole('button', { name: 'Reorder Kid two' }), { key: 'ArrowUp' });
    expect(reorderGoals.mock.calls[1][1]).toEqual({ valueId: VALUE._id, parentId: 'a', ids: ['k2', 'k1'] });
  });

  test('reorderWithHidden keeps hidden siblings in their slots', () => {
    expect(reorderWithHidden(['a', 'h', 'b', 'c'], ['a', 'b', 'c'], 2, 0)).toEqual(['c', 'h', 'a', 'b']);
  });
});
