import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GoalEditor from '../../canvas/GoalEditor';
import { useAuth } from '../../context/AuthContext';
import { GOAL, PROFILE, VALUE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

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
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'Read more');
    userEvent.click(screen.getByRole('button', { name: /More options/ }));   // DS-23
    fireEvent.change(document.querySelector('input[type=range]'), { target: { value: '4' } });
    userEvent.type(screen.getByPlaceholderText("The least you'd be happy with…"), '1 book');
    userEvent.click(screen.getByRole('button', { name: 'Add Target and Stretch' }));
    userEvent.type(screen.getByPlaceholderText('What success looks like…'), '2 books');
    userEvent.type(screen.getByPlaceholderText('Your best-case result…'), '4 books');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal).toHaveBeenCalledWith('u1', {
      title: 'Read more', weight: 4, value_id: 'v1',
      min: '1 book', mid: '2 books', max: '4 books', measure: null, update_children: false, deadline: null,
    }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedGoal).toHaveBeenCalledWith(expect.objectContaining({ _id: 'new' }));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('[I-04.33] counts in numbers: unit, growing levels, and what is wrong with them', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, measure: null } });
    const type = (label, text) => { userEvent.clear(screen.getByLabelText(label, { selector: 'input' })); if (text) userEvent.type(screen.getByLabelText(label, { selector: 'input' }), text); };
    const save = () => userEvent.click(screen.getByRole('button', { name: 'Save' }));
    userEvent.click(screen.getByLabelText('Count it in numbers'));
    save();
    expect(screen.getAllByText('Say what you count.').length).toBeGreaterThan(0);
    type('What do you count?', 'km');
    save();
    expect(screen.getAllByText('Enter a number for at least one level.').length).toBeGreaterThan(0);
    type('Minimum', '10');
    type('Stretch', '7,5');
    save();
    expect(screen.getAllByText('This number must be higher than the level before.').length).toBeGreaterThan(0);
    type('Stretch', 'many');
    save();
    expect(screen.getAllByText('Enter a number above 0.').length).toBeGreaterThan(0);
    expect(props.updateGoal).not.toHaveBeenCalled();
    type('Stretch', '42,2');
    save();
    expect(props.updateGoal.mock.calls[0][2].measure).toEqual({ unit: 'km', min: 10, mid: null, max: 42.2 });
  });

  test('[I-04.33] a counted goal opens with its numbers; switching it off clears them', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, measure: { unit: 'runs', min: 5, mid: 20, max: null } } });
    expect(screen.getByLabelText('What do you count?')).toHaveValue('runs');
    expect(document.getElementById('measure-mid')).toHaveValue('20');
    userEvent.click(screen.getByLabelText('Count it in numbers'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal.mock.calls[0][2].measure).toBeNull();
  });

  test('creates a child goal', () => {
    const props = renderEditor({ parentGoalId: 'g1' });
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'Child');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal.mock.calls[0][1].parent_goal_id).toBe('g1');
    expect(props.addGoal.mock.calls[0][1].weight).toBe(3);   // DI-005: untouched slider = middle of the scale
  });

  test('deadline switch adds a deadline (defaults to tomorrow)', () => {
    const props = renderEditor();
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'With deadline');
    userEvent.click(screen.getByLabelText('Set a deadline'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const tomorrow = new Date(Date.now() + 86400000);
    const expected = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, '0')}-${String(tomorrow.getDate()).padStart(2, '0')}T00:00:00`;
    expect(props.addGoal.mock.calls[0][1].deadline).toBe(expected);
  });

  test('switching the deadline off sends an explicit null so the API clears it', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, deadline: '2030-01-01T00:00:00' } });
    userEvent.click(screen.getByLabelText('Set a deadline'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal.mock.calls[0][2]).toHaveProperty('deadline', null);
  });

  test('duplicate title shows while typing and blocks Save; an empty title shows after leaving the field (I-04.12)', () => {
    const props = renderEditor({ currentGoals: [GOAL] });
    const title = screen.getByLabelText('Goal');
    userEvent.type(title, 'Weekly dinner');
    expect(title).toHaveAccessibleDescription(expect.stringContaining('You already have a goal with this name.'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal).not.toHaveBeenCalled();
  });

  test('an empty title is reported once the field is left, not while typing (I-04.12)', () => {
    renderEditor();
    const title = screen.getByLabelText('Goal');
    userEvent.type(title, 'x');
    userEvent.clear(title);
    expect(screen.queryByText('Describe your goal.')).toBeNull();
    fireEvent.blur(title);
    expect(screen.getByText('Describe your goal.')).toBeInTheDocument();
    expect(title).toHaveAttribute('aria-invalid', 'true');
  });

  test('edit mode prefills and updates', () => {
    const props = renderEditor({ selectedGoal: { ...GOAL, deadline: '2030-01-01T00:00:00' }, currentGoals: [GOAL] });
    props.updateGoal.mockImplementation((u, id, d, t, ok) => ok({ ...GOAL, ...d }));
    expect(screen.getByDisplayValue('Weekly dinner')).toBeInTheDocument();
    expect(screen.getByLabelText('Set a deadline')).toBeChecked();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal).toHaveBeenCalledWith('u1', 'g1', expect.objectContaining({ deadline: '2030-01-01T00:00:00', min: 'once a month' }), 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('shows fallback errors', () => {
    const props = renderEditor();
    props.addGoal.mockImplementation((u, d, t, ok, err) => err({}));
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'X');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText("We couldn't create the goal. Please try again later.")).toBeInTheDocument();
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
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'Weekly dinner');
    expect(screen.getByRole('button', { name: 'Save' })).toBeEnabled();
  });
});

describe('GoalEditor focus (B-033)', () => {
  const props = () => ({
    value: VALUE, selectedGoal: null, setOpen: vi.fn(), currentGoals: [], addGoal: vi.fn(),
    setSelectedGoal: vi.fn(), updateGoal: vi.fn(), parentGoalId: undefined,
  });

  test('new and edit: the title field', () => {
    const { unmount } = render(<GoalEditor {...props()} />);
    expect(screen.getByPlaceholderText('Describe your goal…')).toHaveFocus();
    unmount();
    render(<GoalEditor {...props()} selectedGoal={GOAL} />);
    expect(screen.getByPlaceholderText('Describe your goal…')).toHaveFocus();
  });

  test('leaving the auto-focused title untouched flags nothing; after typing it does', () => {
    render(<GoalEditor {...props()} />);
    const title = screen.getByPlaceholderText('Describe your goal…');
    fireEvent.blur(title);
    expect(screen.queryByText('Describe your goal.')).toBeNull();
    userEvent.type(title, 'x');
    userEvent.clear(title);
    fireEvent.blur(title);
    expect(screen.getByText('Describe your goal.')).toBeInTheDocument();
  });

  test('opened on Targets: the first target (the title\'s pane is hidden)', () => {
    render(<GoalEditor {...props()} selectedGoal={GOAL} initialSection="measurements" />);
    expect(document.getElementById('min')).toHaveFocus();
  });
});
