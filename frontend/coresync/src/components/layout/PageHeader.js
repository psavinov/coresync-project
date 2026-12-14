import { createContext, useContext } from 'react';
import { Link } from 'react-router-dom';
import Icon from '../common/Icon';
import styles from './PageHeader.module.css';

/**
 * Heading level for page headers. The page header holds the route's h1; while Settings (a dialog route) is open over
 * a page, the shell keeps its own hidden h1 and page headers drop to h2.
 */
export const PageHeadingLevel = createContext(1);

/**
 * App page header (DS-15, Design-System §5.1–§5.3): where am I (optional back link, title, one-line purpose) and the
 * screen's one primary action, right-aligned on desktop; `centered` (the top-level tabs, B-096) centres them all. On phones a screen with the floating + hides the header's
 * primary (pass it with `className="d-none d-lg-inline-flex"`).
 */
export default function PageHeader({ title, purpose, back, actions, id, centered = false, className = '' }) {
  const level = useContext(PageHeadingLevel);
  const Heading = `h${level}`;
  return (
    <header className={`${styles.header} ${centered ? styles.centered : ''} ${className}`.replace(/\s+/g, ' ').trim()}>
      {back && (
        <Link to={back.to} className={styles.back}>
          <Icon name="chevron-left" className="me-1" />{back.label}
        </Link>
      )}
      <div className={styles.row}>
        <div className={styles.text}>
          <Heading id={id} className={styles.title}>{title}</Heading>
          {purpose && <p className={styles.purpose}>{purpose}</p>}
        </div>
        {actions && <div className={styles.actions}>{actions}</div>}
      </div>
    </header>
  );
}
