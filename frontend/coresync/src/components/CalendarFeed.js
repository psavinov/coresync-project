import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import { useConfirm, useToast } from './feedback/FeedbackProvider';
import { toUserMessage } from '../util/api/errorMessages';
import {
  createCalendarFeedAPICall, getCalendarFeedAPICall, revokeCalendarFeedAPICall, webcalUrl,
} from '../util/api/calendar.api';

/**
 * Calendar subscription in Settings → Account (I-15.08): a private read-only ICS URL with the user's actions for
 * Apple, Google or Outlook calendars. Show/copy it, make a new one (the old stops working) or turn it off.
 */
export default function CalendarFeed() {
  const { t, i18n } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { profile } = useAuth();
  const confirm = useConfirm();
  const toast = useToast();
  const userId = profile?._id;
  const [feed, setFeed] = useState(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!userId) return;
    getCalendarFeedAPICall(userId, profile?.token).then(setFeed, () => setFeed({ enabled: false, url: null }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  const run = (call, onDone, fallback) => {
    setBusy(true);
    call(userId, profile?.token).then((data) => { setBusy(false); setCopied(false); onDone(data); },
      (error) => { setBusy(false); toast.error(toUserMessage(error, fallback)); });
  };
  const create = () => run(createCalendarFeedAPICall, setFeed, t('calendar_feed.failed'));
  const regenerate = async () => {
    const ok = await confirm({ title: t('calendar_feed.regenerate_title'), message: t('calendar_feed.regenerate_confirm'),
      confirmLabel: t('calendar_feed.regenerate'), cancelLabel: tc('action.cancel') });
    if (ok) run(createCalendarFeedAPICall, (data) => { setFeed(data); toast.success(t('calendar_feed.regenerated')); }, t('calendar_feed.failed'));
  };
  const revoke = async () => {
    const ok = await confirm({ title: t('calendar_feed.revoke_title'), message: t('calendar_feed.revoke_confirm'),
      confirmLabel: t('calendar_feed.revoke'), cancelLabel: tc('action.cancel'), danger: true });
    if (ok) run(revokeCalendarFeedAPICall, () => setFeed({ enabled: false, url: null }), t('calendar_feed.failed'));
  };
  const copy = () => navigator.clipboard?.writeText(feed.url).then(() => setCopied(true), () => {});
  const lastFetched = feed?.last_fetched_at
    ? t('calendar_feed.last_fetched', { date: new Date(feed.last_fetched_at).toLocaleString(i18n.language, { dateStyle: 'medium', timeStyle: 'short' }) })
    : t('calendar_feed.never_fetched');

  return (
    <section aria-labelledby="calendar-feed-title" className="mt-4">
      <div className="cs-setting-row">
        <div>
          <h3 id="calendar-feed-title" className="h6 mb-1">{t('calendar_feed.title')}</h3>
          <p className="mb-0 small text-muted">{t('calendar_feed.info')}</p>
        </div>
        {feed && !feed.enabled && (
          <Button size="sm" variant="outline-primary" className="flex-shrink-0" disabled={busy} onClick={create}>
            {t('calendar_feed.create')}
          </Button>
        )}
      </div>
      {feed?.enabled && feed.url && (
        <div className="mt-2">
          <label htmlFor="calendar-feed-url" className="form-label small mb-1">{t('calendar_feed.url_label')}</label>
          <div className="d-flex gap-2">
            <input id="calendar-feed-url" className="form-control form-control-sm" readOnly value={feed.url}
              onFocus={(e) => e.target.select()} />
            <Button size="sm" variant="outline-secondary" className="flex-shrink-0" onClick={copy}>
              {copied ? t('calendar_feed.copied') : t('calendar_feed.copy')}
            </Button>
          </div>
          <p className="small text-muted mt-1 mb-2">{t('calendar_feed.status', { privacy: t('calendar_feed.private'), fetched: lastFetched })}</p>
          <div className="cs-setting-actions d-flex flex-wrap gap-2 justify-content-end">
            <Button size="sm" variant="outline-secondary" href={webcalUrl(feed.url)}>{t('calendar_feed.open')}</Button>
            <Button size="sm" variant="outline-secondary" disabled={busy} onClick={regenerate}>{t('calendar_feed.regenerate')}</Button>
            <Button size="sm" variant="outline-danger" disabled={busy} onClick={revoke}>{t('calendar_feed.revoke')}</Button>
          </div>
        </div>
      )}
    </section>
  );
}
