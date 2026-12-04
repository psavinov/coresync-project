import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import Discover from './Discover';
import Invites from './Invites';

export const SECTIONS = [
  { key: 'discover', to: '/app/community' },
  { key: 'invites', to: '/app/community/invites' },
];

/** The Community section (plans/06 §6.7): sub-navigation as real links, so each part has a URL. */
export default function Community() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const active = /^\/app\/community\/invites\/?$/.test(pathname) ? 'invites' : 'discover';
  return (
    <>
      <nav aria-label={t('community.sections')} className="mb-3">
        <ul className="nav nav-pills">
          {SECTIONS.map((section) => (
            <li key={section.key} className="nav-item">
              <Link to={section.to} className={`nav-link ${active === section.key ? 'active' : ''}`}
                aria-current={active === section.key ? 'page' : undefined}>
                {t(`community.section.${section.key}`)}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {active === 'invites' ? <Invites /> : <Discover />}
    </>
  );
}
