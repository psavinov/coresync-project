import styles from './Shell.module.css';
import { useTranslation } from 'react-i18next';

export const MAIN_ID = 'content';

/**
 * "Skip to content" (I-04.03, WCAG 2.4.1): the first focusable element; visible only when focused. Moves focus
 * to <main> itself, so the next Tab starts inside the content.
 */
export default function SkipLink() {
  const { t } = useTranslation('common');
  const skip = (event) => {
    const main = document.getElementById(MAIN_ID);
    if (!main) return;
    event.preventDefault();
    main.focus();
    main.scrollIntoView?.({ block: 'start' });
  };
  return <a href={`#${MAIN_ID}`} className={`${styles.skipLink} visually-hidden-focusable`} onClick={skip}>{t('app.skip_to_content')}</a>;
}
