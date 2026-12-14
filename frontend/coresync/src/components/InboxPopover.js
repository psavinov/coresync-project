import { forwardRef } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Popover from 'react-bootstrap/Popover';
import Icon from './common/Icon';
import { activeLanguage } from '../i18n';
import styles from './Header.module.css';
import EmptyState from './common/EmptyState';

const GROUPS = ['today', 'earlier'];
const ICON = {
  'reminder.due': 'bell', 'report.ready': 'report', 'security.alert': 'warning', 'system.notice': 'info',
  'invite.received': 'category-community', 'invite.accepted': 'category-community', 'message.received': 'email',
  'insight.new': 'sparkles',
};

/**
 * Where a notification leads (I-08.15): reminders → Today, reports → Report, security → Settings › Security;
 * community invites → Invites / Contacts, a message → its chat (I-06.17).
 */
export function linkFor(notification) {
  switch (notification.type) {
    case 'reminder.due': return '/app';
    case 'report.ready': return '/app/report';
    case 'insight.new': return '/app/report';          // I-16.09: the weekly AI recap is on the report
    case 'security.alert': return '/settings/security';
    case 'system.notice': return notification.i18n?.code === 'ROLE_CHANGED' ? '/settings/subscription' : '/settings';
    case 'invite.received': return '/app/community/invites';
    case 'invite.accepted': return '/app/community/contacts';
    case 'message.received': return notification.data?.conversation_id
      ? `/app/community/chat/${encodeURIComponent(notification.data.conversation_id)}` : '/app/community/contacts';
    default: return '/app';
  }
}

export function relativeTime(iso, now = new Date(), lang = activeLanguage()) {
  const seconds = Math.round((new Date(iso).getTime() - now.getTime()) / 1000);
  const rtf = new Intl.RelativeTimeFormat(lang, { numeric: 'auto' });
  const abs = Math.abs(seconds);
  if (abs < 60) return rtf.format(seconds, 'second');
  if (abs < 3600) return rtf.format(Math.round(seconds / 60), 'minute');
  if (abs < 86400) return rtf.format(Math.round(seconds / 3600), 'hour');
  return rtf.format(Math.round(seconds / 86400), 'day');
}

/** Today / Earlier, by the reader's local calendar day. */
export function groupByDay(items, now = new Date()) {
  const today = now.toDateString();
  return {
    today: items.filter((n) => new Date(n.created_at).toDateString() === today),
    earlier: items.filter((n) => new Date(n.created_at).toDateString() !== today),
  };
}

/** A router link inside the app; a plain link when the header renders outside the router. */
function Target({ inRouter, to, children, ...props }) {
  return inRouter ? <Link to={to} {...props}>{children}</Link> : <a href={to} {...props}>{children}</a>;
}

/** The sentence for a notification, from its i18n code and params (plan 1); a generic line for unknown codes. */
export function notificationText(t, item) {
  const code = item.i18n?.code?.toLowerCase() || 'generic';
  return t(`inbox.codes.${code}`, { ...(item.i18n?.params || {}), defaultValue: t('inbox.generic') });
}

function InboxItem({ item, onOpen, inRouter }) {
  const { t } = useTranslation('common');
  const text = notificationText(t, item);
  return (
    <li>
      <Target inRouter={inRouter} to={linkFor(item)}
        className={`btn btn-link text-start text-reset w-100 d-flex gap-2 ${item.read_at ? '' : 'fw-semibold'}`}
        onClick={() => onOpen(item)}>
        <Icon name={ICON[item.type] || 'info'} />
        <span className="flex-grow-1">
          {text}
          <small className="d-block text-muted fw-normal">{relativeTime(item.created_at)}</small>
        </span>
        {!item.read_at && <span className="visually-hidden">{t('inbox.unread')}</span>}
      </Target>
    </li>
  );
}

/** The bell's dropdown (I-08.15): newest notifications grouped Today / Earlier, Mark all read. */
const InboxPopover = forwardRef(function InboxPopover({ items, loading, unread, onOpen, onMarkAll, inRouter = false, ...popoverProps }, ref) {
  const { t } = useTranslation('common');
  const groups = groupByDay(items || []);
  return (
    // A non-modal dialog, not react-bootstrap's default role "tooltip": it holds links and a button (B-014).
    <Popover id="popover-notifications" className={styles.popoverNotifications} ref={ref} {...popoverProps}
      role="dialog" aria-labelledby="inbox-title">
      <Popover.Header as="div" className="d-flex align-items-center justify-content-between gap-2">
        <h2 id="inbox-title" className="h6 m-0">{t('inbox.title')}</h2>
        {unread > 0 && (
          <button type="button" className="btn btn-link btn-sm p-0" onClick={onMarkAll}>{t('inbox.mark_all')}</button>
        )}
      </Popover.Header>
      <Popover.Body>
        {loading && !items?.length && <p className="text-center m-auto">{t('app.loading')}</p>}
        {!loading && !items?.length && <EmptyState compact className="m-auto">{t('inbox.empty')}</EmptyState>}
        {GROUPS.filter((key) => groups[key].length).map((key) => (
          <section key={key} aria-label={t(`inbox.${key}`)}>
            <h3 className="h6 text-muted mt-2">{t(`inbox.${key}`)}</h3>
            <ul className="list-unstyled m-0">
              {groups[key].map((item) => <InboxItem key={item.id} item={item} onOpen={onOpen} inRouter={inRouter} />)}
            </ul>
          </section>
        ))}
      </Popover.Body>
    </Popover>
  );
});

export default InboxPopover;
