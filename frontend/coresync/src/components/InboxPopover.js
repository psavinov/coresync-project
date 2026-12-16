import { forwardRef, useEffect, useRef } from 'react';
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
    // RP-05: the weekly report opens as its recap
    case 'report.ready':
      if (notification.data?.report_id && notification.data?.trigger === 'weekly') {
        return `/app/report/${encodeURIComponent(notification.data.report_id)}/recap?from=notification`;
      }
    // falls through: RP-01, the saved report the notification announced, not today's live one
    case 'insight.new': return notification.data?.report_id
      ? `/app/report/${encodeURIComponent(notification.data.report_id)}` : '/app/report';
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
  const params = item.i18n?.params || {};
  if (code === 'report_ready' && typeof params.alignment === 'number' && params.expected) {   // RP-05: say the numbers
    return t('inbox.codes.report_ready_numbers', { alignment: params.alignment, done: params.done ?? 0, expected: params.expected });
  }
  return t(`inbox.codes.${code}`, { ...(item.i18n?.params || {}), defaultValue: t('inbox.generic') });
}

/**
 * B-111: on phones and tablets (below the `lg` breakpoint) the inbox is a sheet fixed under the header, 8 px from both
 * edges, instead of a popover Popper measures: the first open was placed from a measure taken before the list (and
 * its size) was there and showed partly off-screen until the second open. This modifier replaces Popper's computed
 * styles there, so size and place are right from the first frame; the list scrolls inside (body), the footer stays.
 */
export const SHEET_QUERY = '(max-width: 991.98px)';
const SHEET_GAP = 8;
export const INBOX_POPPER_CONFIG = {
  modifiers: [{
    name: 'inboxSheet', enabled: true, phase: 'beforeWrite', requires: ['computeStyles'],
    fn: ({ state }) => {
      if (!window.matchMedia?.(SHEET_QUERY).matches) return;
      const top = Math.round(state.elements.reference.getBoundingClientRect().bottom + SHEET_GAP);
      state.styles.popper = {
        position: 'fixed', top: `${top}px`, left: `${SHEET_GAP}px`, right: `${SHEET_GAP}px`, transform: 'none',
        width: 'auto', maxWidth: 'none', margin: 0,
        maxHeight: `calc(100dvh - ${top}px - var(--cs-shell-bottom, 0px) - ${SHEET_GAP}px)`,
      };
      state.styles.arrow = { display: 'none' };
    },
  }],
};

// B-110: the dismiss/clear/undo buttons remove or replace themselves; stopping the click keeps the popover's
// rootClose from reading it as a click outside (the target is already gone from the DOM by then).
const keepOpen = (fn) => (event) => { event.stopPropagation(); fn(); };

function InboxItem({ item, onOpen, onDismiss, inRouter }) {
  const { t } = useTranslation('common');
  const text = notificationText(t, item);
  return (
    <li className={`d-flex align-items-start ${styles.inboxItem}`}>
      <Target inRouter={inRouter} to={linkFor(item)}
        className={`btn btn-link text-start text-reset flex-grow-1 d-flex gap-2 ${item.read_at ? '' : 'fw-semibold'}`}
        onClick={() => onOpen(item)}>
        <Icon name={ICON[item.type] || 'info'} />
        <span className="flex-grow-1">
          {text}
          <small className="d-block text-muted fw-normal">{relativeTime(item.created_at)}</small>
        </span>
        {!item.read_at && <span className="visually-hidden">{t('inbox.unread')}</span>}
      </Target>
      {onDismiss && (
        <button type="button" className={`btn btn-link d-inline-flex align-items-center justify-content-center flex-shrink-0 ${styles.inboxDismiss}`} aria-label={t('inbox.dismiss', { text })}
          title={t('action.dismiss')} onClick={keepOpen(() => onDismiss(item))}>
          <Icon name="close" />
        </button>
      )}
    </li>
  );
}

/**
 * The bell's dropdown (I-08.15): newest notifications grouped Today / Earlier, Mark all read. B-110: each row has a
 * dismiss (×; on a mouse it shows on hover or focus, on touch always); the footer clears the read ones ("Clear read",
 * only while some are still unread, else it would equal "Clear all") or all of them. Each leaves an Undo in the
 * footer until the popover closes (no timer to beat).
 */
const InboxPopover = forwardRef(function InboxPopover({ items, loading, unread, onOpen, onMarkAll, onDismiss, onClearRead,
  onClearAll, undo = null, onUndo, inRouter = false, popper, className, ...popoverProps }, ref) {
  const { t } = useTranslation('common');
  const groups = groupByDay(items || []);
  const hasRead = (items || []).some((n) => n.read_at);
  const hasUnread = (items || []).some((n) => !n.read_at);
  const showClearRead = onClearRead && hasRead && hasUnread;
  const showClearAll = onClearAll && (items || []).length > 0;
  const undoRef = useRef(null);
  useEffect(() => { if (undo) undoRef.current?.focus(); }, [undo]);   // the dismissed row took the focus with it
  // B-110: Popper placed the popover while it still said "Loading…"; re-place it when the content changes, or on a
  // phone the loaded list overflowed the right edge of the screen.
  useEffect(() => { popper?.scheduleUpdate?.(); }, [popper, items, loading, undo]);
  return (
    // A non-modal dialog, not react-bootstrap's default role "tooltip": it holds links and a button (B-014).
    // B-111: Overlay passes its own className; merged, or it replaced ours (the width rules never applied).
    <Popover id="popover-notifications" className={[styles.popoverNotifications, className].filter(Boolean).join(' ')} ref={ref}
      popper={popper} {...popoverProps}
      role="dialog" aria-labelledby="inbox-title">
      <Popover.Header as="div" className="d-flex align-items-center justify-content-between gap-2">
        <h2 id="inbox-title" className="h6 m-0">{t('inbox.title')}</h2>
        {unread > 0 && (
          <button type="button" className="btn btn-link btn-sm p-0" onClick={keepOpen(onMarkAll)}>{t('inbox.mark_all')}</button>
        )}
      </Popover.Header>
      <Popover.Body>
        {loading && !items?.length && <p className="text-center m-auto">{t('app.loading')}</p>}
        {!loading && !items?.length && <EmptyState compact className="m-auto">{t('inbox.empty')}</EmptyState>}
        {GROUPS.filter((key) => groups[key].length).map((key) => (
          <section key={key} aria-label={t(`inbox.${key}`)}>
            <h3 className="h6 text-muted mt-2">{t(`inbox.${key}`)}</h3>
            <ul className="list-unstyled m-0">
              {groups[key].map((item) => <InboxItem key={item.id} item={item} onOpen={onOpen} onDismiss={onDismiss} inRouter={inRouter} />)}
            </ul>
          </section>
        ))}
      </Popover.Body>
      {(undo || showClearRead || showClearAll) && (
        <div className={`d-flex align-items-center justify-content-between gap-2 px-3 border-top ${styles.inboxFooter}`}>
          {undo ? (
            <>
              <span role="status" className="small">{undo.count ? t('inbox.cleared', { count: undo.count }) : t('inbox.dismissed')}</span>
              <button ref={undoRef} type="button" className="btn btn-link btn-sm" onClick={keepOpen(onUndo)}>{t('action.undo')}</button>
            </>
          ) : (
            <span className="d-flex gap-3 ms-auto">
              {showClearRead && <button type="button" className="btn btn-link btn-sm" onClick={keepOpen(onClearRead)}>{t('inbox.clear_read')}</button>}
              {showClearAll && <button type="button" className="btn btn-link btn-sm" onClick={keepOpen(onClearAll)}>{t('inbox.clear_all')}</button>}
            </span>
          )}
        </div>
      )}
    </Popover>
  );
});

export default InboxPopover;
