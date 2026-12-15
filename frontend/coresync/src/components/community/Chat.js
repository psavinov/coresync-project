import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Avatar from '../common/Avatar';
import UpgradePrompt from '../common/UpgradePrompt';
import { useEntitlement } from '../../context/useEntitlement';
import { useConfirm, useToast } from '../feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationsContext';
import { refreshSocialBadge } from '../../context/useSocialBadge';
import { activeLanguage } from '../../i18n';
import {
  getContactsAPICall, getConversationsAPICall, getMessagesAPICall, markConversationReadAPICall, pollMessagesAPICall,
  sendMessageAPICall,
} from '../../util/api/social.api';
import ContactActions, { personName } from './ContactActions';
import { ChatStartNote } from './SafetyTips';
import styles from './Chat.module.css';

export const CHAT_POLL_MS = 5000;
/** With a live SSE stream (I-06.26) new messages arrive as `chat.message` pings; polling is only the safety net. */
export const CHAT_POLL_LIVE_MS = 30000;
export const MESSAGE_MAX = 2000;
const CONTACTS_PATH = '/app/community/contacts';
const DOT = ' · ';

/** Ascending by id (ULIDs sort by time); later copies of the same id win (fresh `read` flags). */
export function mergeMessages(current, incoming) {
  const byId = new Map(current.map((m) => [m.id, m]));
  incoming.forEach((m) => byId.set(m.id, m));
  return [...byId.values()].sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
}

/**
 * The poll cursor: just before my oldest message the other person hasn't read yet, so the answer also refreshes
 * its "Seen" state; otherwise the newest message. Null when the thread is empty.
 */
export function pollCursor(messages) {
  const firstUnseen = messages.findIndex((m) => m.mine && m.read === false);
  if (firstUnseen > 0) return messages[firstUnseen - 1].id;
  if (firstUnseen === 0) return null;
  return messages.length ? messages[messages.length - 1].id : null;
}

/** Where the "New messages" marker goes: before the oldest of the last `unread` messages from the other person. */
export function unreadMarker(messages, unread) {
  if (!unread) return null;
  const theirs = messages.filter((m) => !m.mine);
  return theirs[Math.max(0, theirs.length - unread)]?.id || null;
}

/**
 * Community › Chat (I-06.22, plans/06 §6.5/§6.7): one conversation with a contact.
 *
 * History loads newest page first ("Show earlier messages" for more); the start of the thread shows the safety note.
 * While open it polls every 5 s with `If-None-Match` (paused while the tab is hidden); with the SSE stream open,
 * `chat.message` / `chat.read` pings (I-06.26) fetch at once and the poll slows to 30 s. New messages from the other
 * person are announced in a polite live region and marked read. Bodies are plain text: never links or HTML.
 * Sending: Enter sends, Shift+Enter adds a line; a CONTENT_WARNING (contact details early on) asks first and resends
 * with `confirm: true`. Removed/blocked conversations answer 404: the page says so and links back to Contacts.
 */
export default function Chat({ conversationId }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const navigate = useNavigate();
  const live = useNotifications();
  const [contact, setContact] = useState(null);
  const [messages, setMessages] = useState([]);
  const [olderCursor, setOlderCursor] = useState(null);
  const [state, setState] = useState('loading');     // loading | ready | gone | error
  const [marker, setMarker] = useState(null);
  const [announcement, setAnnouncement] = useState('');
  const [draft, setDraft] = useState('');
  const [draftError, setDraftError] = useState('');
  const [planError, setPlanError] = useState(null);
  // B-076: without chat on the plan the composer is replaced by the upgrade note (unknown entitlements: the server decides).
  const canChat = useEntitlement('social.chat') !== false;
  const [sending, setSending] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const tokenRef = useRef(profile.token);
  tokenRef.current = profile.token;
  const messagesRef = useRef(messages);
  messagesRef.current = messages;
  const etag = useRef(null);
  const scroller = useRef(null);
  const section = useRef(null);
  const stickToBottom = useRef(true);
  const name = personName(contact?.person);
  const dateFormat = useMemo(() => new Intl.DateTimeFormat(activeLanguage(), { dateStyle: 'medium', timeStyle: 'short' }), []);

  const markRead = useCallback(() => {
    markConversationReadAPICall(tokenRef.current, conversationId).then(refreshSocialBadge, () => {});
  }, [conversationId]);

  const fail = useCallback((failure) => {
    if (failure?.status === 404) setState('gone');
    else setState((current) => (current === 'loading' ? 'error' : current));
  }, []);

  const load = useCallback(async () => {
    setState('loading');
    etag.current = null;
    try {
      const [contacts, conversations, page] = await Promise.all([
        getContactsAPICall(tokenRef.current),
        getConversationsAPICall(tokenRef.current).catch(() => null),
        getMessagesAPICall(tokenRef.current, conversationId),
      ]);
      const found = (contacts.items || []).find((c) => c.conversation_id === conversationId);
      if (!found) { setState('gone'); return; }
      const ascending = [...(page.items || [])].reverse();
      const unread = (conversations?.data?.items || []).find((c) => c.id === conversationId)?.unread || 0;
      setContact(found);
      setMessages(ascending);
      setOlderCursor(page.next_before || null);
      setMarker(unreadMarker(ascending, unread));
      stickToBottom.current = true;
      setState('ready');
      if (unread) markRead();
    } catch (failure) {
      fail(failure);
    }
  }, [conversationId, fail, markRead]);

  useEffect(() => { load(); }, [load]);

  const poll = useCallback(async () => {
    if (typeof document !== 'undefined' && document.hidden) return;
    const current = messagesRef.current;
    const cursor = pollCursor(current);
    try {
      let incoming;
      if (cursor) {
        const out = await pollMessagesAPICall(tokenRef.current, conversationId, cursor, etag.current);
        etag.current = out.etag;
        if (out.notModified) return;
        incoming = out.data?.items || [];
      } else {
        incoming = [...((await getMessagesAPICall(tokenRef.current, conversationId)).items || [])].reverse();
      }
      const known = new Set(current.map((m) => m.id));
      const fresh = incoming.filter((m) => !known.has(m.id) && !m.mine);
      setMessages((now) => mergeMessages(now, incoming));
      if (fresh.length) {
        const last = fresh[fresh.length - 1];
        // B-077: they're marked read at once, so the unread count can't place the marker: it goes above the first
        // message that arrived while the chat was open, and stays until the user replies or reopens the chat.
        setMarker((current) => current || fresh[0].id);
        setAnnouncement(fresh.length === 1
          ? t('community.chat.new_message', { name, body: last.body })
          : t('community.chat.new_messages', { name, count: fresh.length, body: last.body }));
        markRead();
      }
    } catch (failure) {
      if (failure?.status === 404) setState('gone');
    }
  }, [conversationId, markRead, name, t]);

  const streaming = live?.status === 'open';
  useEffect(() => {
    if (state !== 'ready') return undefined;
    const timer = setInterval(poll, streaming ? CHAT_POLL_LIVE_MS : CHAT_POLL_MS);
    const onVisible = () => { if (!document.hidden) poll(); };
    document.addEventListener('visibilitychange', onVisible);
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', onVisible); };
  }, [state, poll, streaming]);

  useEffect(() => {
    if (state !== 'ready' || !live?.subscribe) return undefined;
    return live.subscribe((event) => {
      if ((event.event === 'chat.message' || event.event === 'chat.read') && event.data?.conversation_id === conversationId) {
        etag.current = null;
        poll();
      }
    });
  }, [state, live, conversationId, poll]);

  // Follow new messages only when the reader is already at the bottom (don't yank them out of the history).
  useLayoutEffect(() => {
    const el = scroller.current;
    if (el && stickToBottom.current) el.scrollTop = el.scrollHeight;
  }, [messages]);
  // B-113: on opening, the history box scrolled to its end but the page didn't: on a phone the box's bottom (the latest
  // messages) and the composer were below the screen. Bring the end of the chat into view once, above the tab bar
  // (scroll-margin-bottom on the section).
  useLayoutEffect(() => {
    if (state === 'ready') section.current?.scrollIntoView?.({ block: 'end' });
  }, [state]);
  // B-113: content that grows after that scroll (web fonts, wrapping) kept the end out of view; stay at the bottom
  // while the reader hasn't scrolled up.
  useEffect(() => {
    const el = scroller.current;
    if (state !== 'ready' || !el || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(() => { if (stickToBottom.current) el.scrollTop = el.scrollHeight; });
    [...el.children].forEach((child) => observer.observe(child));
    return () => observer.disconnect();
  }, [state]);
  const onScroll = () => {
    const el = scroller.current;
    if (el) stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  };

  const loadOlder = async () => {
    setLoadingOlder(true);
    stickToBottom.current = false;
    try {
      const page = await getMessagesAPICall(tokenRef.current, conversationId, olderCursor);
      setMessages((now) => mergeMessages(now, page.items || []));
      setOlderCursor(page.next_before || null);
    } catch (failure) {
      if (failure?.status === 404) setState('gone'); else toast.error(failure);
    } finally {
      setLoadingOlder(false);
    }
  };

  const send = async (confirmed = false) => {
    const body = draft.trim();
    if (!body) return;
    if (body.length > MESSAGE_MAX) { setDraftError(t('community.chat.too_long', { max: MESSAGE_MAX })); return; }
    setSending(true);
    setDraftError('');
    setPlanError(null);
    try {
      const message = await sendMessageAPICall(tokenRef.current, conversationId, body, confirmed);
      stickToBottom.current = true;
      setMessages((now) => mergeMessages(now, [message]));
      setMarker(null);
      setDraft('');
    } catch (failure) {
      const code = failure?.code;
      if (code === 'CONTENT_WARNING') {
        setSending(false);
        const ok = await confirm({ title: t('community.chat.warning_title'), message: t('community.chat.warning_body'),
          confirmLabel: t('community.chat.send_anyway') });
        if (ok) await send(true);
        return;
      }
      if (code === 'CONTENT_BLOCKED') {
        setDraftError(t(failure.body?.findings?.includes('SPAM') ? 'community.chat.blocked_spam' : 'community.chat.blocked_words'));
      } else if (code === 'FEATURE_NOT_AVAILABLE' || code === 'LIMIT_REACHED') {
        setPlanError(failure.body);
      } else if (code === 'SOCIAL_SUSPENDED') {
        setDraftError(t('community.chat.suspended'));
      } else if (failure?.status === 404) {
        setState('gone');
      } else {
        toast.error(failure);
      }
    } finally {
      setSending(false);
    }
  };

  const onKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent?.isComposing) {
      event.preventDefault();
      if (!sending) send();
    }
  };

  if (state === 'loading') return <p role="status" className="text-muted">{t('community.chat.loading')}</p>;
  if (state === 'gone') {
    return (
      <div role="alert" data-testid="chat-gone">
        <p>{t('community.chat.gone')}</p>
        <Link to={CONTACTS_PATH}>{t('community.chat.back')}</Link>
      </div>
    );
  }
  if (state === 'error') {
    return (
      <div role="alert">
        <p>{t('community.chat.error')}</p>
        <Button variant="secondary" onClick={load}>{t('community.discover.retry')}</Button>
      </div>
    );
  }

  const person = contact.person || {};
  return (
    <section ref={section} aria-labelledby="chat-title" className="d-flex flex-column gap-2 overflow-visible"
      style={{ scrollMarginBottom: 'calc(var(--cs-shell-bottom, 0px) + var(--cs-space-3))' }}>
      <div className="d-flex align-items-center gap-2">
        <Link to={CONTACTS_PATH} className="small">{t('community.chat.back')}</Link>
      </div>
      <header className="d-flex align-items-center gap-2 border-bottom pb-2">
        <Avatar seed={person.id || contact.id} imageUrl={person.avatar_url} size={40} />
        <h2 className="h5 mb-0 flex-grow-1" id="chat-title">
          {name}
          {person.display_name && person.handle && <span className="text-muted fw-normal small ms-2">@{person.handle}</span>}
        </h2>
        <ContactActions contact={contact} onGone={() => navigate(CONTACTS_PATH)} onReported={setAnnouncement} />
      </header>
      <div className="visually-hidden" aria-live="polite" role="status" data-testid="chat-live">{announcement}</div>
      {/* A scrollable region must be reachable by keyboard (axe scrollable-region-focusable). */}
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
      <div ref={scroller} onScroll={onScroll} tabIndex={0} role="region" aria-labelledby="chat-history-label"
        className="overflow-auto" style={{ maxHeight: '60vh' }}>
        <span id="chat-history-label" className="visually-hidden">{t('community.chat.history', { name })}</span>
        {olderCursor ? (
          <div className="text-center my-2">
            <Button size="sm" variant="ghost" onClick={loadOlder} disabled={loadingOlder}>
              {t('community.chat.older')}
            </Button>
          </div>
        ) : <ChatStartNote />}
        <ol className="list-unstyled d-grid gap-2 mb-0" data-testid="chat-messages">
          {messages.map((message) => (
            <MessageItem key={message.id} message={message} name={name} t={t} dateFormat={dateFormat}
              newMarker={message.id === marker} />
          ))}
        </ol>
      </div>
      {!canChat ? <div className="border-top pt-2"><UpgradePrompt feature="social.chat" /></div> : (
      <Form onSubmit={(event) => { event.preventDefault(); if (!sending) send(); }} noValidate className="border-top pt-2">
        <Form.Group controlId="chat-composer">
          <Form.Label className="visually-hidden">{t('community.chat.composer_label', { name })}</Form.Label>
          <Form.Control as="textarea" rows={2} value={draft} isInvalid={Boolean(draftError)}
            placeholder={t('community.chat.placeholder')} aria-describedby="chat-composer-help"
            onChange={(e) => { setDraft(e.target.value); setDraftError(''); }} onKeyDown={onKeyDown} />
          <Form.Text id="chat-composer-help" muted>{t('community.chat.composer_help')}</Form.Text>
          {draftError && <Form.Control.Feedback type="invalid" role="alert">{draftError}</Form.Control.Feedback>}
        </Form.Group>
        {planError && <UpgradePrompt error={planError} className="mt-2" />}
        <div className="d-flex justify-content-end mt-2">
          <Button type="submit" disabled={sending}>{t('community.chat.send')}</Button>
        </div>
      </Form>
      )}
    </section>
  );
}

function MessageItem({ message, name, t, dateFormat, newMarker }) {
  const when = new Date(message.created_at);
  return (
    <>
      {newMarker && (
        <li className="text-center small fw-semibold text-danger border-top pt-1" data-testid="chat-unread-marker">
          {t('community.chat.new_marker')}
        </li>
      )}
      <li className={`d-flex ${message.mine ? 'justify-content-end' : 'justify-content-start'}`} data-testid="chat-message">
        <div className={`${styles.bubble} ${message.mine ? styles.bubbleMine : styles.bubbleTheirs}`}>
          <span className="visually-hidden">{message.mine ? t('community.chat.you_said') : t('community.chat.they_said', { name })}</span>
          {/* Plain text only (plans/06 §6.5): no auto-linking, no HTML. */}
          <p className="mb-1" style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{message.body}</p>
          <p className={`small mb-0 ${message.mine ? styles.meta : 'text-muted'}`}>
            <time dateTime={message.created_at}>{Number.isNaN(when.getTime()) ? '' : dateFormat.format(when)}</time>
            {message.mine && `${DOT}${message.read ? t('community.chat.seen') : t('community.chat.sent')}`}
          </p>
        </div>
      </li>
    </>
  );
}
