import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ActionEditor from '../../canvas/ActionEditor';
import ActionsDisplay from '../../canvas/ActionsDisplay';
import { useAuth } from '../../context/AuthContext';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import * as googleOAuth from '@react-oauth/google'; // mocked in setupTests.js

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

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

// Popovers stay mounted while fading out, so the newest picker is the last match.
const pickDay = (day) => fireEvent.click(screen.getAllByText(day).pop());

const save = () => userEvent.click(screen.getByRole('button', { name: 'Save' }));

describe('ActionEditor', () => {
  test('defaults the summary to the goal target text', () => {
    renderEditor();
    expect(screen.getByDisplayValue('once a month')).toBeInTheDocument();
    expect(screen.getByText('Add action reminder')).toBeInTheDocument();
  });

  test('creates a repeating action with an end date', () => {
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok({ _id: 'new', ...d }));
    userEvent.click(screen.getByLabelText('Repeat this action reminder'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'weekly');
    userEvent.click(document.getElementById('endDate'));
    pickDay('20');
    userEvent.click(screen.getByLabelText('Notify me'));
    save();
    expect(props.addAction).toHaveBeenCalledWith('u1', {
      goal_id: 'g1', value_id: 'v1', summary: 'once a month', repeat: true, type: 'min',
      notify: true, google: false, start_date: '2024-05-10T08:00:00', end_date: '2024-05-20T08:00:00',
      repeat_rule: 'weekly',
    }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('choosing a start date updates the payload', () => {
    const { props } = renderEditor();
    userEvent.click(document.getElementById('startDate'));
    pickDay('15');
    userEvent.click(screen.getByLabelText('Repeat this action reminder'));
    userEvent.click(document.getElementById('endDate'));
    pickDay('25');
    save();
    expect(props.addAction.mock.calls[0][1].start_date).toBe('2024-05-15T08:00:00');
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

  test('repeating actions require an end date', () => {
    const { props } = renderEditor();
    userEvent.click(screen.getByLabelText('Repeat this action reminder'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addAction).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Choose an end date for the repeating reminder.');
  });

  test('edit mode updates the existing action', () => {
    const action = { ...ACTION, repeat: true, repeat_rule: 'weekly', end_date: '2024-06-01T10:00:00' };
    const { props } = renderEditor({ action });
    props.updateAction.mockImplementation((u, id, d, t, ok) => ok(d));
    expect(screen.getByLabelText('Add to my Google Calendar')).toBeDisabled();
    expect(screen.getByLabelText('Repeat this action reminder')).toBeChecked();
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

  test('Google Calendar: lists owned calendars and creates the event', async () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    fetch
      .mockResolvedValueOnce({ json: () => Promise.resolve({ items: [
        { id: 'c1', summary: 'Main', accessRole: 'owner' },
        { id: 'c2', summary: 'Shared', accessRole: 'reader' },
      ] }) })
      .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ id: 'evt' }) });
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok(d));

    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    expect(trigger).toHaveBeenCalled();
    await act(async () => { trigger.options.onSuccess({ access_token: 'gat' }); await flushMicrotasks(); });
    expect(fetch.mock.calls[0][0]).toBe('https://www.googleapis.com/calendar/v3/users/me/calendarList');

    const select = screen.getByLabelText('Google Calendar');
    expect(screen.queryByText('Shared')).toBeNull();
    userEvent.selectOptions(select, 'c1');
    await act(async () => { save(); await flushMicrotasks(); });

    const [url, init] = fetch.mock.calls[1];
    expect(url).toBe('https://www.googleapis.com/calendar/v3/calendars/c1/events?sendUpdates=none');
    expect(init.headers.Authorization).toBe('Bearer gat');
    const event = JSON.parse(init.body);
    expect(event.summary).toBe('once a month');
    expect(event.description).toBe('Family › Weekly dinner');
    // one-off: one hour long, no recurrence
    expect(new Date(event.end.dateTime) - new Date(event.start.dateTime)).toBe(60 * 60 * 1000);
    expect(event.recurrence).toEqual([]);
    expect(event.attendees).toEqual([{ email: 'ada@example.com' }]);
    expect(screen.getByText('Action reminder successfully added to your Google Calendar!')).toBeInTheDocument();
  });

  test('[FE-02] recurring Google events: UNTIL in UTC, occurrence ends at the chosen end time', async () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    fetch
      .mockResolvedValueOnce({ json: () => Promise.resolve({ items: [{ id: 'c1', summary: 'Main', accessRole: 'owner' }] }) })
      .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({}) });
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok(d));
    userEvent.click(screen.getByLabelText('Repeat this action reminder'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'weekly');
    userEvent.click(document.getElementById('endDate'));
    pickDay('20');
    fireEvent.change(screen.getByLabelText('End time'), { target: { value: '09:30' } });
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    await act(async () => { trigger.options.onSuccess({ access_token: 'gat' }); await flushMicrotasks(); });
    userEvent.selectOptions(screen.getByLabelText('Google Calendar'), 'c1');
    await act(async () => { save(); await flushMicrotasks(); });

    const event = JSON.parse(fetch.mock.calls[1][1].body);
    const until = new Date(2024, 4, 20, 9, 30).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
    expect(event.recurrence).toEqual([`RRULE:FREQ=WEEKLY;UNTIL=${until}`]);
    expect(new Date(event.end.dateTime) - new Date(event.start.dateTime)).toBe(90 * 60 * 1000);
  });

  test('Google Calendar failures are reported but the action is kept', async () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    vi.spyOn(console, 'log').mockImplementation(() => {});
    fetch
      .mockResolvedValueOnce({ json: () => Promise.resolve({ items: [{ id: 'c1', summary: 'Main', accessRole: 'owner' }] }) })
      .mockResolvedValueOnce({ ok: false, json: () => Promise.resolve({ error: { message: 'quota' } }) });
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok(d));
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    await act(async () => { trigger.options.onSuccess({ access_token: 'gat' }); await flushMicrotasks(); });
    await act(async () => { save(); await flushMicrotasks(); });
    expect(screen.getByText('Action reminder added successfully, but there was an error adding it to your Google Calendar.')).toBeInTheDocument();
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('Google login failure shows an error', () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    renderEditor();
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    act(() => trigger.options.onError());
    expect(screen.getByText('Unable to get Google calendars, please try again later.')).toBeInTheDocument();
  });

  test('[FE-01] a one-off action keeps the chosen start time (dates are never mutated)', () => {
    const { props } = renderEditor();
    fireEvent.change(document.querySelectorAll('input[type=time]')[0], { target: { value: '09:30' } });
    save();
    expect(props.addAction.mock.calls[0][1].start_date).toBe('2024-05-10T09:30:00');
  });

  test('[FE-02] "Bi-weekly" is saved as the backend rule "bi-weekly"', () => {
    const { props } = renderEditor();
    userEvent.click(screen.getByLabelText('Repeat this action reminder'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'bi-weekly');
    userEvent.click(document.getElementById('endDate'));
    pickDay('20');
    save();
    expect(props.addAction.mock.calls[0][1].repeat_rule).toBe('bi-weekly');
  });

  test('[FE-02] editing shows the stored repeat rule (select is uncontrolled)', () => {
    renderEditor({ action: { ...ACTION, repeat: true, repeat_rule: 'monthly', end_date: '2024-06-01T10:00:00' } });
    expect(screen.getByLabelText('Repeat')).toHaveValue('monthly');
  });
});

describe('ActionsDisplay', () => {
  const renderDisplay = (overrides = {}) => {
    const props = { goal: GOAL, value: VALUE, actions: [], setOpen: vi.fn(), type: 'min', deleteAction: vi.fn(), updateAction: vi.fn(), addAction: vi.fn(), ...overrides };
    render(<ActionsDisplay {...props} />, FEEDBACK);
    return props;
  };

  test('empty state offers to create an action', () => {
    renderDisplay();
    expect(screen.getByText(/You don't have any actions for the "Weekly dinner" goal/)).toBeInTheDocument();
    userEvent.click(screen.getByText('create one'));
    expect(screen.getByText('Add action reminder')).toBeInTheDocument();
  });

  test('lists actions with dates and repeat info', () => {
    renderDisplay({ actions: [ACTION, { ...ACTION, _id: 'a2', summary: 'Gym', repeat: true, repeat_rule: 'weekly', end_date: '2024-06-01T10:00:00' }] });
    expect(screen.getByText('Call mom')).toBeInTheDocument();
    expect(screen.getByText('05/10/2024 09:00')).toBeInTheDocument();
    expect(screen.getByText(/\(repeat weekly\)/)).toBeInTheDocument();
    expect(screen.getByText(/Family/)).toBeInTheDocument();
  });

  test('edit opens the editor for that action', () => {
    renderDisplay({ actions: [ACTION] });
    userEvent.click(document.querySelector('.cs-icon-edit').closest('button'));
    expect(screen.getByDisplayValue('Call mom')).toBeInTheDocument();
  });

  test('add button opens a blank editor', () => {
    renderDisplay({ actions: [ACTION] });
    userEvent.click(document.querySelector('.cs-icon-calendar-plus').closest('button'));
    expect(screen.getByText('Add action reminder')).toBeInTheDocument();
  });

  test('delete is soft with Undo; errors are shown (I-04.06)', async () => {
    const props = renderDisplay({ actions: [ACTION] });
    const undo = vi.fn();
    props.deleteAction.mockImplementationOnce((u, id, t, ok) => ok({}, undo))
      .mockImplementationOnce((u, id, t, ok, err) => err({ message: 'gone' }));
    const btn = document.querySelector('.cs-icon-trash').closest('button');
    userEvent.click(btn);
    expect(props.deleteAction).toHaveBeenCalledWith('u1', 'a1', 'jwt-token', expect.any(Function), expect.any(Function));
    expect(screen.getByText('Deleted "Call mom".')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    expect(undo).toHaveBeenCalled();
    userEvent.click(btn);
    expect(await screen.findByText('gone')).toBeInTheDocument();
  });

  test('close', () => {
    const props = renderDisplay();
    userEvent.click(screen.getByText('Close'));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });
});
