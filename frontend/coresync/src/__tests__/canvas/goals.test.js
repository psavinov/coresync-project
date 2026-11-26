import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Accordion from 'react-bootstrap/Accordion';
import GoalEditor from '../../canvas/GoalEditor';
import GoalCard from '../../canvas/GoalCard';
import GoalsDisplay from '../../canvas/GoalsDisplay';
import { useAuth } from '../../context/AuthContext';
import { useCanvas } from '../../context/CanvasContext';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../context/CanvasContext', () => ({ useCanvas: vi.fn() }));

let canvas;
beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  canvas = { getGoals: vi.fn() };
  useCanvas.mockReturnValue(canvas);
});

describe('GoalEditor', () => {
  const renderEditor = (overrides = {}) => {
    const props = {
      value: VALUE, selectedGoal: null, setOpen: vi.fn(), currentGoals: [], addGoal: vi.fn(),
      setSelectedGoal: vi.fn(), updateGoal: vi.fn(), parentGoalId: undefined, ...overrides,
    };
    render(<GoalEditor {...props} />);
    return props;
  };

  test('creates a goal with targets', () => {
    const props = renderEditor();
    props.addGoal.mockImplementation((u, data, t, ok) => ok({ _id: 'new', ...data }));
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'Read more');
    fireEvent.change(document.querySelector('input[type=range]'), { target: { value: '4' } });
    userEvent.click(screen.getByText('Measurements'));
    userEvent.type(screen.getByPlaceholderText('Describe minimum goal target...'), '1 book');
    userEvent.type(screen.getByPlaceholderText('Describe acceptable goal target...'), '2 books');
    userEvent.type(screen.getByPlaceholderText('Describe maximum goal target...'), '4 books');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal).toHaveBeenCalledWith('u1', {
      title: 'Read more', weight: 4, value_id: 'v1',
      min: '1 book', mid: '2 books', max: '4 books', update_children: false, deadline: null,
    }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedGoal).toHaveBeenCalledWith(expect.objectContaining({ _id: 'new' }));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('creates a child goal', () => {
    const props = renderEditor({ parentGoalId: 'g1' });
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'Child');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal.mock.calls[0][1].parent_goal_id).toBe('g1');
  });

  test('deadline switch adds a deadline (defaults to tomorrow)', () => {
    const props = renderEditor();
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'With deadline');
    userEvent.click(screen.getByLabelText('Set Deadline'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const tomorrow = new Date(Date.now() + 86400000);
    const expected = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, '0')}-${String(tomorrow.getDate()).padStart(2, '0')}T00:00:00`;
    expect(props.addGoal.mock.calls[0][1].deadline).toBe(expected);
  });

  test('switching the deadline off sends an explicit null so the API clears it', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, deadline: '2030-01-01T00:00:00' } });
    userEvent.click(screen.getByLabelText('Set Deadline'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal.mock.calls[0][2]).toHaveProperty('deadline', null);
  });

  test('duplicate title shows while typing and blocks Save; an empty title shows after leaving the field (I-04.12)', () => {
    const props = renderEditor({ currentGoals: [GOAL] });
    const title = screen.getByLabelText('Goal');
    userEvent.type(title, 'Weekly dinner');
    expect(title).toHaveAccessibleDescription(expect.stringContaining('You already have a goal with the same title'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal).not.toHaveBeenCalled();
  });

  test('an empty title is reported once the field is left, not while typing (I-04.12)', () => {
    renderEditor();
    const title = screen.getByLabelText('Goal');
    userEvent.type(title, 'x');
    userEvent.clear(title);
    expect(screen.queryByText('Enter a title for your goal.')).toBeNull();
    fireEvent.blur(title);
    expect(screen.getByText('Enter a title for your goal.')).toBeInTheDocument();
    expect(title).toHaveAttribute('aria-invalid', 'true');
  });

  test('edit mode prefills and updates', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, deadline: '2030-01-01T00:00:00' }, currentGoals: [GOAL] });
    props.updateGoal.mockImplementation((u, id, d, t, ok) => ok({ ...GOAL, ...d }));
    expect(screen.getByDisplayValue('Weekly dinner')).toBeInTheDocument();
    expect(screen.getByLabelText('Set Deadline')).toBeChecked();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal).toHaveBeenCalledWith('u1', 'g1', expect.objectContaining({ deadline: '2030-01-01T00:00:00', min: 'once a month' }), 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('shows fallback errors', () => {
    const props = renderEditor();
    props.addGoal.mockImplementation((u, d, t, ok, err) => err({}));
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'X');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText('Unable to create a goal, please try again later.')).toBeInTheDocument();
  });

  test('[FE-03] editing a goal saves the new title', () => {
    const props = renderEditor({ selectedGoal: GOAL });
    const input = screen.getByDisplayValue('Weekly dinner');
    userEvent.clear(input);
    userEvent.type(input, 'Monthly dinner');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal.mock.calls[0][2].title).toBe('Monthly dinner');
  });

  test('[FE-03] duplicate-title check is scoped to the current value', () => {
    renderEditor({ currentGoals: [{ ...GOAL, value_id: 'other-value' }] });
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'Weekly dinner');
    expect(screen.getByRole('button', { name: 'Save' })).toBeEnabled();
  });
});

describe('GoalCard', () => {
  const renderCard = (overrides = {}, profile = PROFILE) => {
    useAuth.mockReturnValue({ profile });
    const props = {
      value: VALUE, goal: GOAL, childGoals: [], goals: [GOAL], setSelectedGoal: vi.fn(),
      addGoal: vi.fn(), updateGoal: vi.fn(), selectedGoal: null, deleteGoal: vi.fn(),
      actions: [], addAction: vi.fn(), updateAction: vi.fn(), deleteAction: vi.fn(), ...overrides,
    };
    const utils = render(<Accordion alwaysOpen><GoalCard {...props} /></Accordion>, FEEDBACK);
    return { props, ...utils };
  };

  test('renders title, weight, targets and lifetime label', () => {
    renderCard();
    expect(screen.getByText('Weekly dinner')).toBeInTheDocument();
    expect(screen.getByText('once a month')).toBeInTheDocument();
    expect(screen.getByText('twice a month')).toBeInTheDocument();
    expect(screen.getByText('every week')).toBeInTheDocument();
    expect(screen.getByText('Lifetime goal')).toBeInTheDocument();
  });

  test('missing targets show warnings; deadline is shown', () => {
    renderCard({ goal: { ...GOAL, min: '', mid: '', max: '', deadline: '2030-01-15T00:00:00' } });
    expect(screen.getByText(/No minimum target set/)).toBeInTheDocument();
    expect(screen.getByText(/No acceptable target set/)).toBeInTheDocument();
    expect(screen.getByText(/No maximum target set/)).toBeInTheDocument();
    expect(screen.getByText('01/15/2030')).toBeInTheDocument();
  });

  test('clicking the card selects the goal', () => {
    const { props, container } = renderCard();
    userEvent.click(container.querySelector('.canvas-node-title'));
    expect(props.setSelectedGoal).toHaveBeenCalledWith(GOAL);
  });

  test('selected goal is highlighted, achieved goal shows a badge', () => {
    const { container } = renderCard({ selectedGoal: GOAL, goal: { ...GOAL, achieved: true } });
    expect(container.querySelector('.selected-goal')).toBeInTheDocument();
    expect(container.querySelector('.label-badge')).toBeInTheDocument();
  });

  test('marking as achieved updates and reloads goals', () => {
    const { props, container } = renderCard();
    props.updateGoal.mockImplementation((u, id, d, t, ok) => ok());
    userEvent.click(container.querySelector('.cs-icon-check.goal-handler'));
    expect(props.updateGoal).toHaveBeenCalledWith('u1', 'g1', { achieved: true, update_children: false }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(canvas.getGoals).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
  });

  test('marking a parent as achieved can cascade to children', async () => {
    const child = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Child' };
    const { props, container } = renderCard({ childGoals: [child], goals: [GOAL, child] });
    userEvent.click(container.querySelector('.cs-icon-check.goal-handler'));
    expect(await screen.findByText(/mark them as achieved/)).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Yes, all of them' }));
    await waitFor(() => expect(props.updateGoal.mock.calls[0][2]).toEqual({ achieved: true, update_children: true }));
  });

  test('"Only this goal" updates the parent without its children', async () => {
    const child = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Child' };
    const { props, container } = renderCard({ childGoals: [child], goals: [GOAL, child] });
    userEvent.click(container.querySelector('.cs-icon-check.goal-handler'));
    userEvent.click(await screen.findByRole('button', { name: 'Only this goal' }));
    await waitFor(() => expect(props.updateGoal.mock.calls[0][2]).toEqual({ achieved: true, update_children: false }));
  });

  test('un-achieving an achieved goal', () => {
    const { props, container } = renderCard({ goal: { ...GOAL, achieved: true } });
    userEvent.click(container.querySelector('.cs-icon-uncheck.goal-handler'));
    expect(props.updateGoal.mock.calls[0][2]).toEqual({ achieved: false, update_children: false });
  });

  test('update errors are shown as an error toast', async () => {
    const { props, container } = renderCard();
    props.updateGoal.mockImplementation((u, id, d, t, ok, err) => err({ message: 'nope' }));
    userEvent.click(container.querySelector('.cs-icon-check.goal-handler'));
    expect(await screen.findByText('nope')).toBeInTheDocument();
  });

  test('delete is soft with Undo (I-04.06)', async () => {
    const { props, container } = renderCard();
    const undo = vi.fn((done, fail) => fail({ message: 'Restore the value first.' }));
    props.deleteGoal.mockImplementation((u, id, t, ok) => ok({}, undo));
    userEvent.click(container.querySelector('.cs-icon-trash'));
    expect(props.deleteGoal).toHaveBeenCalledWith('u1', 'g1', 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedGoal).toHaveBeenCalledWith(null);
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    expect(await screen.findByText('Restore the value first.')).toBeInTheDocument(); // a failed undo is reported
  });

  test('delete errors are shown as an error toast', async () => {
    const { props, container } = renderCard();
    props.deleteGoal.mockImplementation((u, id, t, ok, err) => err({ message: 'Server is down.' }));
    userEvent.click(container.querySelector('.cs-icon-trash'));
    expect(await screen.findByText('Server is down.')).toBeInTheDocument();
  });

  test('edit and add-child open the goal editor', () => {
    const { container } = renderCard();
    userEvent.click(container.querySelector('.cs-icon-edit'));
    expect(screen.getByDisplayValue('Weekly dinner')).toBeInTheDocument();
    userEvent.click(screen.getByText('Close'));
    userEvent.click(container.querySelector('.cs-icon-sub-goal'));
    expect(screen.getByText('New Goal')).toBeInTheDocument();
  });

  test('children are rendered with an expand toggle', () => {
    const child = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Child goal' };
    renderCard({ childGoals: [child], goals: [GOAL, child] });
    expect(screen.getByText('Child goal')).toBeInTheDocument();
    userEvent.click(screen.getByText('Show child goals'));
    expect(screen.getByText('Hide child goals')).toBeInTheDocument();
  });

  test('[FE-04] action reminders are offered to every user, not only Google sign-ins', () => {
    renderCard();
    expect(document.querySelectorAll('.cs-icon-calendar-plus')).toHaveLength(3);
  });

  test('[FE-16] goal action icons are keyboard accessible', () => {
    const { props } = renderCard();
    const edit = screen.getByRole('button', { name: 'Edit goal Weekly dinner' });
    expect(edit).toHaveAttribute('tabindex', '0');
    require('@testing-library/react').fireEvent.keyDown(screen.getByRole('button', { name: 'Mark Weekly dinner as achieved' }), { key: 'Enter' });
    expect(props.updateGoal).toHaveBeenCalled();
  });

  test('Google users see per-target action counts and can open them', () => {
    vi.spyOn(console, 'log').mockImplementation(() => {});
    const actions = [ACTION, { ...ACTION, _id: 'a2' }, { ...ACTION, _id: 'a3', type: 'max' }];
    renderCard({ actions }, { ...PROFILE, source: 'google' });
    const counts = [...document.querySelectorAll('.action-count-label')].map((n) => n.textContent);
    expect(counts).toEqual(['2', '0', '1']);
    userEvent.click(document.querySelectorAll('.cs-icon-calendar')[0].closest('button'));
    expect(screen.getAllByText('Call mom')).toHaveLength(2); // only the two 'min' actions
  });

  test('Google users can open the action editor for a target', () => {
    vi.spyOn(console, 'log').mockImplementation(() => {});
    renderCard({}, { ...PROFILE, source: 'google' });
    userEvent.click(document.querySelectorAll('.cs-icon-calendar-plus')[1].closest('button'));
    expect(screen.getByText('Add action reminder')).toBeInTheDocument();
    expect(screen.getByDisplayValue('twice a month')).toBeInTheDocument();
  });

  test('more than 9 actions shows 9+', () => {
    vi.spyOn(console, 'log').mockImplementation(() => {});
    const actions = Array.from({ length: 10 }, (_, i) => ({ ...ACTION, _id: `a${i}` }));
    renderCard({ actions }, { ...PROFILE, source: 'google' });
    expect(document.querySelector('.action-count-label').textContent).toBe('9+');
  });

  test('[FE-04] rendering does not log to the console', () => {
    const log = vi.spyOn(console, 'log').mockImplementation(() => {});
    renderCard({}, { ...PROFILE, source: 'google' });
    expect(log).not.toHaveBeenCalled();
  });
});

describe('GoalsDisplay', () => {
  const props = (overrides = {}) => ({
    value: VALUE, goals: [], addGoal: vi.fn(), updateGoal: vi.fn(), setSelectedGoal: vi.fn(),
    selectedGoal: null, deleteGoal: vi.fn(), actions: [], addAction: vi.fn(),
    updateAction: vi.fn(), deleteAction: vi.fn(), ...overrides,
  });

  test('empty state offers to create a goal', () => {
    render(<GoalsDisplay {...props()} />);
    userEvent.click(screen.getByText('create one'));
    expect(screen.getByText('New Goal')).toBeInTheDocument();
  });

  test('renders root goals with their children', () => {
    const child = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Child' };
    render(<GoalsDisplay {...props({ goals: [GOAL, child] })} />);
    expect(screen.getAllByText('Weekly dinner')).toHaveLength(1);
    expect(screen.getByText('Child')).toBeInTheDocument();
  });

  test('"Hide achieved goals" filters roots and direct children', () => {
    const achievedRoot = { ...GOAL, _id: 'g3', title: 'Done root', achieved: true };
    const achievedChild = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Done child', achieved: true };
    render(<GoalsDisplay {...props({ goals: [GOAL, achievedChild, achievedRoot] })} />);
    expect(screen.getByText('Done root')).toBeInTheDocument();
    userEvent.click(screen.getByLabelText('Hide achieved goals'));
    expect(screen.queryByText('Done root')).toBeNull();
    expect(screen.queryByText('Done child')).toBeNull();
    expect(screen.getByText('Weekly dinner')).toBeInTheDocument();
  });

  test('[FE-04] "Hide achieved goals" also hides achieved grandchildren', () => {
    const child = { ...GOAL, _id: 'g2', parent_goal_id: 'g1', title: 'Child' };
    const grandchild = { ...GOAL, _id: 'g3', parent_goal_id: 'g2', title: 'Done grandchild', achieved: true };
    render(<GoalsDisplay {...props({ goals: [GOAL, child, grandchild] })} />);
    userEvent.click(screen.getByLabelText('Hide achieved goals'));
    expect(screen.queryByText('Done grandchild')).toBeNull();
  });
});
