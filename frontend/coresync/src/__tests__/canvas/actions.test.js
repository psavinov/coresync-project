import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ActionEditor from '../../canvas/ActionEditor';
import { useAuth } from '../../context/AuthContext';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import * as googleOAuth from '@react-oauth/google'; // mocked in setupTests.js

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
// The summary's action ideas (I-04.18) are tested in actionEditorIdeas.test.js; here fetch is for Google only.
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

  test('[B-004] without a Google client id: no calendar option, Google never initialises, saving works', () => {
    vi.stubEnv('REACT_APP_GOOGLE_CLIENT_ID', '');
    const trigger = googleOAuth.__googleLoginTrigger;
    trigger.mockClear();
    trigger.options = undefined;
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok({ _id: 'new', ...d }));
    expect(screen.queryByLabelText('Add to my Google Calendar')).toBeNull();
    save();
    expect(props.addAction).toHaveBeenCalled();
    expect(props.setOpen).toHaveBeenCalledWith(false);
    expect(trigger.options).toBeUndefined();                          // the hook never ran
    expect(trigger).not.toHaveBeenCalled();
  });

  test('[B-004] Google only initialises once the calendar option is ticked', () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    trigger.mockClear();
    trigger.options = undefined;
    renderEditor();
    expect(trigger.options).toBeUndefined();
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    expect(trigger.options.scope).toMatch(/calendar/);
    expect(trigger).toHaveBeenCalledTimes(1);
  });

  test('[I-07.12] no calendar option when the plan excludes it; unknown entitlements still show it', () => {
    const off = { features: { 'actions.google_calendar': false } };
    useAuth.mockReturnValue({ profile: { ...PROFILE, source: 'google' }, entitlements: off });
    const { unmount } = renderEditor();
    expect(screen.queryByLabelText('Add to my Google Calendar')).toBeNull();
    unmount();
    renderEditor({ action: { ...ACTION, google: true } });               // an existing action keeps its read-only switch
    expect(screen.getByLabelText('Add to my Google Calendar')).toBeDisabled();
  });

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
    userEvent.click(screen.getByRole('button', { name: /More options/ }));   // DS-23: reminders are optional
    userEvent.click(screen.getByLabelText('Notify me'));
    save();
    expect(props.addAction).toHaveBeenCalledWith('u1', {
      goal_id: 'g1', value_id: 'v1', summary: 'once a month', repeat: true, type: 'min',
      notify: true, google: false, start_date: '2024-05-10T09:00:00', end_date: '2024-05-20T09:00:00',   // DS-23: next full hour
      repeat_rule: 'weekly',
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

  test('repeating actions require an end date', () => {
    const { props } = renderEditor();
    userEvent.click(screen.getByLabelText('Repeat this action'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addAction).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Choose an end date for the repeating action.');
  });

  test('edit mode updates the existing action', () => {
    const action = { ...ACTION, repeat: true, repeat_rule: 'weekly', end_date: '2024-06-01T10:00:00' };
    const { props } = renderEditor({ action });
    props.updateAction.mockImplementation((u, id, d, t, ok) => ok(d));
    expect(screen.getByLabelText('Add to my Google Calendar')).toBeDisabled();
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
    expect(screen.getByText('Action added to your Google Calendar.')).toBeInTheDocument();
  });

  test('[FE-02] recurring Google events: UNTIL in UTC, occurrence ends at the chosen end time', async () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    fetch
      .mockResolvedValueOnce({ json: () => Promise.resolve({ items: [{ id: 'c1', summary: 'Main', accessRole: 'owner' }] }) })
      .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({}) });
    const { props } = renderEditor();
    props.addAction.mockImplementation((u, d, t, ok) => ok(d));
    userEvent.click(screen.getByLabelText('Repeat this action'));
    userEvent.selectOptions(screen.getByLabelText('Repeat'), 'weekly');
    setDay('endDate', '20');
    fireEvent.change(screen.getByLabelText('End time'), { target: { value: '10:30' } });
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    await act(async () => { trigger.options.onSuccess({ access_token: 'gat' }); await flushMicrotasks(); });
    userEvent.selectOptions(screen.getByLabelText('Google Calendar'), 'c1');
    await act(async () => { save(); await flushMicrotasks(); });

    const event = JSON.parse(fetch.mock.calls[1][1].body);
    const until = new Date(2024, 4, 20, 10, 30).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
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
    expect(screen.getByText("Action saved, but we couldn't add it to your Google Calendar.")).toBeInTheDocument();
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('Google login failure shows an error', () => {
    const trigger = googleOAuth.__googleLoginTrigger;
    renderEditor();
    userEvent.click(screen.getByLabelText('Add to my Google Calendar'));
    act(() => trigger.options.onError());
    expect(screen.getByText("We couldn't load your Google calendars. Please try again later.")).toBeInTheDocument();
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
