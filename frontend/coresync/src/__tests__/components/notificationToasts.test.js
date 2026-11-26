import { act, render, screen } from '@testing-library/react';
import NotificationToasts, { claimToast, inQuietHours } from '../../components/NotificationToasts';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationsContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../context/NotificationsContext', () => ({ useNotifications: vi.fn() }));

let listener;
const emit = (data) => act(() => { listener({ event: 'notification.created', data }); });
const note = (extra) => ({ id: `n${Math.random()}`, type: 'reminder.due', priority: 'high', read_at: null,
  i18n: { code: 'REMINDER_DUE', params: { summary: 'Call mom' } }, ...extra });

beforeEach(() => {
  localStorage.clear();
  useAuth.mockReturnValue({ profile: PROFILE });
  useNotifications.mockReturnValue({ subscribe: (fn) => { listener = fn; return () => {}; } });
  fetch.mockReturnValue(jsonResponse({ quiet_hours: null }));
});

describe('high-priority toasts (I-08.16)', () => {
  test('a high-priority notification pops up politely; normal ones do not', async () => {
    render(<FeedbackProvider><NotificationToasts /></FeedbackProvider>);
    emit(note({ priority: 'normal', i18n: { code: 'REPORT_READY', params: {} } }));
    expect(screen.queryByText('Your weekly report is ready')).toBeNull();
    emit(note());
    const toast = await screen.findByText('Reminder: Call mom');
    expect(toast.closest('[aria-live="polite"]')).not.toBeNull();
  });

  test('one toast per notification across tabs', () => {
    expect(claimToast('n1')).toBe(true);
    expect(claimToast('n1')).toBe(false);              // another tab already showed it
    expect(claimToast('n2')).toBe(true);
  });

  test('quiet hours silence everything but security alerts', async () => {
    fetch.mockReturnValue(jsonResponse({ quiet_hours: { start: '00:00', end: '23:59' } }));
    render(<FeedbackProvider><NotificationToasts /></FeedbackProvider>);
    await act(async () => {});
    emit(note());
    expect(screen.queryByText('Reminder: Call mom')).toBeNull();
    emit(note({ type: 'security.alert', i18n: { code: 'PASSWORD_CHANGED', params: {} } }));
    expect(await screen.findByText('Your password was changed')).toBeInTheDocument();
  });

  test('quiet-hours maths wraps past midnight', () => {
    const at = (h, m) => new Date(2026, 0, 1, h, m);
    const night = { start: '22:00', end: '07:00' };
    expect(inQuietHours(night, at(23, 0))).toBe(true);
    expect(inQuietHours(night, at(6, 59))).toBe(true);
    expect(inQuietHours(night, at(7, 0))).toBe(false);
    expect(inQuietHours({ start: '13:00', end: '14:00' }, at(13, 30))).toBe(true);
    expect(inQuietHours(null, at(3, 0))).toBe(false);
  });
});
