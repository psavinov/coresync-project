import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import Avatar from '../common/Avatar';
import { relativeTime } from '../InboxPopover';
import { useAuth } from '../../context/AuthContext';
import { refreshSocialBadge } from '../../context/useSocialBadge';
import { getContactsAPICall, getConversationsAPICall } from '../../util/api/social.api';
import ContactActions, { personName } from './ContactActions';
import CountBadge from './CountBadge';
import EmptyState from '../common/EmptyState';

const DOT = ' · ';

export const chatPath = (conversationId) => `/app/community/chat/${encodeURIComponent(conversationId)}`;

/**
 * Community › Contacts (I-06.22, plans/06 §6.7): people you're connected with, newest activity first: avatar,
 * name and handle, the last message (plain text), unread count, and a ⋯ menu (Remove / Block / Report).
 * Leaving the list is announced in a polite live region; nothing reloads.
 */
export default function Contacts() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const [items, setItems] = useState(null);
  const [unread, setUnread] = useState({});
  const [failed, setFailed] = useState(false);
  const [announcement, setAnnouncement] = useState('');

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const [contacts, conversations] = await Promise.all([
        getContactsAPICall(profile.token),
        getConversationsAPICall(profile.token).catch(() => null),
      ]);
      setItems(contacts.items || []);
      const counts = {};
      (conversations?.data?.items || []).forEach((c) => { counts[c.id] = c.unread; });
      setUnread(counts);
    } catch {
      setFailed(true);
    }
  }, [profile.token]);

  useEffect(() => { load(); }, [load]);

  const gone = (id, message) => {
    setItems((current) => (current || []).filter((item) => item.id !== id));
    setAnnouncement(message);
    refreshSocialBadge();
  };

  return (
    // B-051: overflow-visible beats the global `section { overflow: hidden }` (base.css), which clipped the ⋯ menu.
    <section aria-labelledby="contacts-title" className="overflow-visible">
      <h2 className="h4" id="contacts-title">{t('community.contacts.title')}</h2>
      <div className="visually-hidden" aria-live="polite" role="status">{announcement}</div>
      {failed && (
        <div role="alert">
          <p>{t('community.contacts.error')}</p>
          <Button variant="secondary" onClick={load}>{t('community.discover.retry')}</Button>
        </div>
      )}
      {!failed && items === null && <p role="status" className="text-muted">{t('community.contacts.loading')}</p>}
      {!failed && items?.length === 0 && (
        <EmptyState illustration="community" data-testid="contacts-empty"
          action={<Link className="btn btn-secondary" to="/app/community">{t('community.section.discover')}</Link>}>
          {t('community.contacts.empty')}
        </EmptyState>
      )}
      {!failed && items?.length > 0 && (
        <ul className="list-unstyled d-grid gap-2">
          {items.map((item) => (
            <li key={item.id}>
              <ContactRow item={item} unread={unread[item.conversation_id] || 0} t={t}
                onGone={(message) => gone(item.id, message)} onReported={setAnnouncement} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function ContactRow({ item, unread, t, onGone, onReported }) {
  const person = item.person || {};
  const name = personName(person);
  const titleId = `contact-${item.id}`;
  return (
    <article className="border rounded p-3 d-flex align-items-center gap-3" aria-labelledby={titleId} data-testid="contact">
      <Avatar seed={person.id || item.id} imageUrl={person.avatar_url} size={40} />
      <div className="flex-grow-1" style={{ minWidth: 0 }}>
        <h3 className="h6 mb-0" id={titleId}>
          {item.conversation_id
            ? <Link to={chatPath(item.conversation_id)}>{name}</Link>
            : name}
          {person.display_name && person.handle && <span className="text-muted fw-normal small ms-2">@{person.handle}</span>}
        </h3>
        <p className="small text-muted mb-0 text-truncate" data-testid="contact-last">
          {item.last_message_preview
            ? <>{item.last_message_preview}{DOT}<time dateTime={item.last_message_at}>{relativeTime(item.last_message_at)}</time></>
            : t('community.contacts.no_messages')}
        </p>
      </div>
      <CountBadge count={unread} label={t('community.contacts.unread', { count: unread })} />
      <ContactActions contact={item} onGone={onGone} onReported={onReported} />
    </article>
  );
}
