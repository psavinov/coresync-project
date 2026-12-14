import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import NotificationSettings, { NOTIFICATION_TYPES } from '../../components/NotificationSettings';
import { useAuth } from '../../context/AuthContext';
import { getNotificationPreferencesAPICall, updateNotificationPreferencesAPICall } from '../../util/api/inbox.api';
import { axeViolations } from '../../test-utils/axe';
import en from '../../locales/en/settings.json';
import ru from '../../locales/ru/settings.json';
import es from '../../locales/es/settings.json';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/inbox.api', () => ({
  getNotificationPreferencesAPICall: vi.fn(), updateNotificationPreferencesAPICall: vi.fn(),
}));

const defaults = () => ({
  types: Object.fromEntries(NOTIFICATION_TYPES.map((t) => [t, { in_app: true, push: false, email: t === 'security.alert' ? 'instant' : 'off' }])),
  quiet_hours: null, morning_summary: null,
});
// The server answers with the merged preferences, as notifications/preferences.update does.
const merge = (prefs, patch) => ({
  ...prefs, ...patch,
  types: Object.fromEntries(Object.entries(prefs.types).map(([t, c]) => [t, { ...c, ...(patch.types?.[t] || {}) }])),
});

let stored;
beforeEach(() => {
  vi.clearAllMocks();
  stored = defaults();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  getNotificationPreferencesAPICall.mockImplementation((id, token, ok) => ok(stored));
  updateNotificationPreferencesAPICall.mockImplementation((id, token, patch, ok) => { stored = merge(stored, patch); ok(stored); });
});

describe('Settings › Notifications (B-068)', () => {
  test('reminder emails are off by default and can be turned on; saved at once; no axe violations', async () => {
    const { container } = render(<NotificationSettings />);
    const email = await screen.findByLabelText('Action reminders by email');
    expect(email).toHaveValue('off');
    userEvent.selectOptions(email, 'instant');
    expect(updateNotificationPreferencesAPICall).toHaveBeenCalledWith('u1', 't', { types: { 'reminder.due': { email: 'instant' } } },
      expect.any(Function), expect.any(Function));
    expect(await screen.findByRole('status')).toHaveTextContent('Saved.');
    expect(screen.getByLabelText('Action reminders by email')).toHaveValue('instant');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('security alerts are locked on; in-app switches save', async () => {
    render(<NotificationSettings />);
    expect(await screen.findByLabelText('Security alerts by email')).toBeDisabled();
    expect(screen.getByLabelText('Security alerts in the app')).toBeDisabled();
    userEvent.click(screen.getByLabelText('Chat messages in the app'));
    expect(updateNotificationPreferencesAPICall.mock.calls[0][2]).toEqual({ types: { 'message.received': { in_app: false } } });
  });

  test('morning summary and quiet hours: on with a default time, the time can change, off clears it', async () => {
    render(<NotificationSettings />);
    userEvent.click(await screen.findByLabelText('Morning summary'));
    expect(updateNotificationPreferencesAPICall.mock.calls.at(-1)[2]).toEqual({ morning_summary: '08:00' });
    const time = await screen.findByLabelText('Time');
    userEvent.clear(time);
    userEvent.type(time, '07:30');
    time.blur();
    expect(updateNotificationPreferencesAPICall.mock.calls.at(-1)[2]).toEqual({ morning_summary: '07:30' });
    userEvent.click(screen.getByLabelText('Quiet hours'));
    expect(updateNotificationPreferencesAPICall.mock.calls.at(-1)[2]).toEqual({ quiet_hours: { start: '22:00', end: '07:00' } });
    expect(await screen.findByLabelText('From')).toHaveValue('22:00');
    userEvent.click(screen.getByLabelText('Morning summary'));
    expect(updateNotificationPreferencesAPICall.mock.calls.at(-1)[2]).toEqual({ morning_summary: null });
  });

  test('a failed save is shown and the choice goes back', async () => {
    updateNotificationPreferencesAPICall.mockImplementation((id, token, patch, ok, fail) => fail({ message: 'Nope.' }));
    render(<NotificationSettings />);
    userEvent.selectOptions(await screen.findByLabelText('Action reminders by email'), 'daily');
    await waitFor(() => expect(screen.getByText('Nope.')).toBeInTheDocument());
    expect(screen.getByLabelText('Action reminders by email')).toHaveValue('off');
  });

  test('every type has a label in en, ru and es', () => {
    [en, ru, es].forEach((catalogue) => {
      NOTIFICATION_TYPES.forEach((t) => expect(catalogue.notifications.types[t.replace('.', '_')]).toBeTruthy());
      expect(catalogue.tabs.notifications).toBeTruthy();
    });
  });
});
