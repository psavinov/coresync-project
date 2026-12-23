import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ActionEditor from '../../canvas/ActionEditor';
import { useAuth } from '../../context/AuthContext';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
// The summary's action ideas (I-04.18) are tested in actionEditorIdeas.test.js.
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getActionSuggestionsAPICall: (u, g, o, t, ok) => ok([]),
}));

const flushMicrotasks = async () => {
  for (let i = 0; i < 10; i += 1) {
    // eslint-disable-next-line no-await-in-loop
    await Promise.resolve();
  }
};

beforeEach(() => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, source: 'google' } });
  vi.useFakeTimers();
  vi.setSystemTime(new Date(2024, 4, 10, 8, 0, 0));
});

const renderEditor = (overrides = {}) => {
  const props = { value: VALUE, goal: GOAL, setOpen: vi.fn(), type: 'min', addAction: vi.fn(), updateAction: vi.fn(), ...overrides };
  const utils = render(<ActionEditor {...props} />, FEEDBACK);
  return { props, ...utils };
};

// Native date fields (I-04.19): type a day in May 2024 (the frozen "today" is 2024-05-10).
const setDay = (id, day) => fireEvent.change(document.getElementById(id), { target: { value: `2024-05-${day}` } });

const save = () => userEvent.click(screen.getByRole('button', { name: 'Save' }));

describe('ActionEditor', () => {
  afterEach(() => vi.unstubAllEnvs());

  test('defaults the summary to the goal target text', () => {
    renderEditor();
    expect(screen.getByDisplayValue('once a month')).toBeInTheDocument();
    expect(screen.getByText('New action')).toBeInTheDocument();
  });

  test('creates a repeating action with an end date', () => {
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok({ _id: 'new', ...d }));
    userEvent.click(screen.getByLabelText('Repeat this action'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'weekly');
    setDay('endDate', '20');
    userEvent.selectOptions(screen.getByLabelText('How long it takes'), '1 h 30 min');
    userEvent.click(screen.getByRole('button', { name: /More options/ }));   // DS-23: reminders are optional
    userEvent.click(screen.getByLabelText('Notify me'));
    save();
    expect(props.addAction).toHaveBeenCalledWith('u1', {
      goal_id: 'g1', value_id: 'v1', summary: 'once a month', repeat: true, type: 'min',
      notify: true, start_date: '2024-05-10T09:00:00', end_date: '2024-05-20T00:00:00',   // DS-23: next full hour
      duration_minutes: 90,
      repeat_rule: 'weekly', weekdays: null,
    }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('choosing a start date updates the payload', () => {
    const { props } = renderEditor();
    setDay('startDate', '15');
    userEvent.click(screen.getByLabelText('Repeat this action'));
    setDay('endDate', '25');
    save();
    expect(props.addAction.mock.calls[0][1].start_date).toBe('2024-05-15T09:00:00');
    expect(props.addAction.mock.calls[0][1].repeat_rule).toBe('daily');
  });

  test('Save requires a summary: inline error, announced summary, focus on the field (I-04.12)', async () => {
    const { props } = renderEditor();
    const summary = screen.getByDisplayValue('once a month');
    userEvent.clear(summary);
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addAction).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Describe the action.');
    expect(summary).toHaveAttribute('aria-invalid', 'true');
    expect(summary).toHaveAccessibleDescription(expect.stringContaining('Describe the action.'));
    await waitFor(() => expect(summary).toHaveFocus());
  });

  test('[I-04.28] a repeating action goes on without an end date', () => {
    const { props } = renderEditor();
    userEvent.click(screen.getByLabelText('Repeat this action'));
    expect(screen.getByLabelText('End date (optional)')).toHaveAccessibleDescription('Leave it empty to keep going.');
    save();
    expect(props.addAction.mock.calls[0][1]).toMatchObject({ repeat: true, repeat_rule: 'daily', end_date: null, duration_minutes: null });
  });

  test('[I-04.28] an older action keeps the length its end time said; the end date can be cleared', () => {
    const { props } = renderEditor({ action: { ...ACTION, repeat: true, repeat_rule: 'daily', end_date: '2024-06-01T09:25:00' } });
    expect(screen.getByLabelText('How long it takes')).toHaveValue('25');       // not one of the presets
    fireEvent.change(document.getElementById('endDate'), { target: { value: '' } });
    save();
    expect(props.updateAction.mock.calls[0][2]).toMatchObject({ end_date: null, duration_minutes: 25 });
  });

  describe('weekdays (I-04.31)', () => {
    const days = () => within(screen.getByRole('group', { name: 'On these days' }));
    const pressed = () => days().getAllByRole('button', { pressed: true }).map((b) => b.textContent);

    test('weekly follows the start date until days are chosen; one always stays', () => {
      const { props } = renderEditor();
      userEvent.click(screen.getByLabelText('Repeat this action'));
      expect(screen.queryByRole('group', { name: 'On these days' })).not.toBeInTheDocument();   // daily
      userEvent.selectOptions(screen.getByLabelText('Repeat'), 'weekly');
      expect(pressed()).toEqual(['Fri']);                                                       // 10 May 2024
      setDay('startDate', '13');
      expect(pressed()).toEqual(['Mon']);
      userEvent.click(days().getByRole('button', { name: 'Mon' }));
      expect(pressed()).toEqual(['Mon']);
      userEvent.click(days().getByRole('button', { name: 'Sun' }));
      userEvent.click(days().getByRole('button', { name: 'Wed' }));
      expect(pressed()).toEqual(['Sun', 'Mon', 'Wed']);                                          // en: from Sunday
      save();
      expect(props.addAction.mock.calls[0][1]).toMatchObject({ repeat_rule: 'weekly', weekdays: [0, 2, 6] });
    });

    test('editing shows the stored days; another rule drops them', () => {
      const { props } = renderEditor({ action: { ...ACTION, repeat: true, repeat_rule: 'bi-weekly', weekdays: [1, 3] } });
      expect(pressed()).toEqual(['Tue', 'Thu']);
      userEvent.selectOptions(screen.getByLabelText('Repeat'), 'daily');
      save();
      expect(props.updateAction.mock.calls[0][2]).toMatchObject({ repeat_rule: 'daily', weekdays: null });
    });
  });

  test('edit mode updates the existing action', () => {
    const action = { ...ACTION, repeat: true, repeat_rule: 'weekly', end_date: '2024-06-01T10:00:00' };
    const { props } = renderEditor({ action });
    props.updateAction.mockImplementation((u, id, d, t, ok) => ok(d));
    expect(screen.getByLabelText('Repeat this action')).toBeChecked();
    save();
    expect(props.updateAction).toHaveBeenCalledWith('u1', 'a1', expect.objectContaining({ summary: 'Call mom', repeat: true, repeat_rule: 'weekly' }), 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('shows API errors', () => {
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok, err) => err({ message: 'Server says no' }));
    save();
    expect(screen.getByText('Server says no')).toBeInTheDocument();
  });

  test('[FE-01] a one-off action keeps the chosen start time (dates are never mutated)', () => {
    const { props } = renderEditor();
    fireEvent.change(document.querySelectorAll('input[type=time]')[0], { target: { value: '09:30' } });
    save();
    expect(props.addAction.mock.calls[0][1].start_date).toBe('2024-05-10T09:30:00');
  });

  test('[FE-02] "Bi-weekly" is saved as the backend rule "bi-weekly"', () => {
    const { props } = renderEditor();
    userEvent.click(screen.getByLabelText('Repeat this action'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'bi-weekly');
    setDay('endDate', '20');
    save();
    expect(props.addAction.mock.calls[0][1].repeat_rule).toBe('bi-weekly');
  });

  test('[FE-02] editing shows the stored repeat rule (select is uncontrolled)', () => {
    renderEditor({ action: { ...ACTION, repeat: true, repeat_rule: 'monthly', end_date: '2024-06-01T10:00:00' } });
    expect(screen.getByLabelText('Repeat')).toHaveValue('monthly');
  });
});

describe('ActionEditor focus (B-033)', () => {
  test('new and edit: the summary field', () => {
    const { unmount } = renderEditor();
    expect(document.getElementById('summary')).toHaveFocus();
    unmount();
    renderEditor({ action: ACTION });
    expect(document.getElementById('summary')).toHaveFocus();
  });
});
