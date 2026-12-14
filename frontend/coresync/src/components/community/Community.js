import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import { useSocialBadge } from '../../context/useSocialBadge';
import Chat from './Chat';
import Contacts from './Contacts';
import CountBadge from './CountBadge';
import Discover from './Discover';
import Invites from './Invites';
import Hint from '../../hints/Hint';
import PageHeader from '../layout/PageHeader';

export const SECTIONS = [
  { key: 'discover', to: '/app/community' },
  { key: 'invites', to: '/app/community/invites', count: 'invites' },
  { key: 'contacts', to: '/app/community/contacts', count: 'messages' },
];

/** Which part a pathname shows; a chat counts as Contacts in the sub-nav. */
export function sectionFor(pathname) {
  const chat = /^\/app\/community\/chat\/([^/]+)\/?$/.exec(pathname);
  if (chat) return { key: 'contacts', conversationId: decodeURIComponent(chat[1]) };
  if (/^\/app\/community\/invites\/?$/.test(pathname)) return { key: 'invites' };
  if (/^\/app\/community\/contacts\/?$/.test(pathname)) return { key: 'contacts' };
  return { key: 'discover' };
}

/**
 * The Community section (plans/06 §6.7): sub-navigation as real links, so each part has a URL. Invites and Contacts
 * carry the badge counts (pending invites, unread messages; I-06.17).
 */
export default function Community() {
  const { t } = useTranslation('common');
  const { pathname } = useLocation();
  const badge = useSocialBadge();
  const { key: active, conversationId } = sectionFor(pathname);
  const labels = {
    invites: (n) => t('community.badge.invites', { count: n }),
    messages: (n) => t('community.badge.messages', { count: n }),
  };
  return (
    <>
      <PageHeader centered className="px-0 pt-0" title={t('nav.community')} purpose={t('page_purpose.community')} />
      <nav aria-label={t('community.sections')} className="mb-3">
        <ul className="nav nav-tabs">   {/* DS-14: page sections are underline tabs */}
          {SECTIONS.map((section) => {
            const count = section.count ? badge[section.count] : 0;
            return (
              <li key={section.key} className="nav-item">
                <Link to={section.to} className={`nav-link ${active === section.key ? 'active' : ''}`}
                  aria-current={active === section.key && !conversationId ? 'page' : undefined}>
                  {t(`community.section.${section.key}`)}
                  {section.count && <CountBadge count={count} label={labels[section.count](count)} className="ms-2" />}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      <Hint id="community.privacy" />
      {conversationId ? <Chat key={conversationId} conversationId={conversationId} />
        : active === 'invites' ? <Invites />
          : active === 'contacts' ? <Contacts /> : <Discover />}
    </>
  );
}
