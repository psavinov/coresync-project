import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationsContext';
import { useToast } from './feedback/FeedbackProvider';
import { notificationText } from './InboxPopover';
import { getNotificationPreferencesAPICall } from '../util/api/inbox.api';

const CLAIMS_KEY = 'coresync-toasted';
const MAX_CLAIMS = 50;

/** One tab claims each notification's toast (I-08.16): the first visible tab to write its id wins. */
export function claimToast(id, storage = window.localStorage) {
  try {
    const claimed = JSON.parse(storage.getItem(CLAIMS_KEY) || '[]');
    if (claimed.includes(id)) return false;
    storage.setItem(CLAIMS_KEY, JSON.stringify([...claimed, id].slice(-MAX_CLAIMS)));
    return true;
  } catch {
    return true;                       // no storage: better a toast per tab than none
  }
}

/** Quiet hours ("22:00"–"07:00", may wrap midnight) at the local time `now`. */
export function inQuietHours(quiet, now = new Date()) {
  if (!quiet?.start || !quiet?.end) return false;
  const minutes = (hhmm) => { const [h, m] = hhmm.split(':').map(Number); return h * 60 + m; };
  const t = now.getHours() * 60 + now.getMinutes();
  const start = minutes(quiet.start);
  const end = minutes(quiet.end);
  return start < end ? t >= start && t < end : t >= start || t < end;
}

/**
 * Toasts for `high` priority notifications (I-08.16) — due reminders, invites, security alerts — in the toast
 * region (`aria-live="polite"`). Only a visible tab shows them, once per notification across tabs, and not during
 * the user's quiet hours (security alerts always show).
 */
export default function NotificationToasts() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const { subscribe } = useNotifications();
  const toast = useToast();
  const quiet = useRef(null);
  const userId = profile?._id;

  useEffect(() => {
    if (!userId) return;
    getNotificationPreferencesAPICall(userId, profile?.token, (prefs) => { quiet.current = prefs?.quiet_hours || null; }, () => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  useEffect(() => subscribe((event) => {
    const item = event.data;
    if (event.event !== 'notification.created' || item?.priority !== 'high' || item.read_at) return;
    if (document.visibilityState === 'hidden') return;
    if (item.type !== 'security.alert' && inQuietHours(quiet.current)) return;
    if (!claimToast(item.id)) return;
    toast.info(notificationText(t, item));
  }), [subscribe, toast, t]);

  return null;
}
