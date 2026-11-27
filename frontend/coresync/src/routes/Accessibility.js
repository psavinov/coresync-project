import { useTranslation } from 'react-i18next';
import { formatDisplayDate } from '../util/dates';
import styles from './Accessibility.module.css';

export const A11Y_EMAIL = 'accessibility@coresync.me';
const REVIEWED = '2026-11-27';
const DONE = ['keyboard', 'screen_readers', 'colour', 'motion', 'zoom', 'forms'];
const LIMITS = ['audit', 'dates', 'translations'];

/** /accessibility (I-04.23, European Accessibility Act): the commitment, what's done, known gaps and how to report. */
export default function Accessibility() {
  const { t } = useTranslation('landing');
  return (
    <article className={styles.page} aria-labelledby="a11y-title">
      <h1 id="a11y-title" className="h2">{t('accessibility.title')}</h1>
      <p className="text-muted">{t('accessibility.updated', { date: formatDisplayDate(REVIEWED) })}</p>
      <h2 className="h4">{t('accessibility.commitment_title')}</h2>
      <p>{t('accessibility.commitment')}</p>
      <h2 className="h4">{t('accessibility.done_title')}</h2>
      <ul>{DONE.map((key) => <li key={key}>{t(`accessibility.done.${key}`)}</li>)}</ul>
      <h2 className="h4">{t('accessibility.limits_title')}</h2>
      <ul>{LIMITS.map((key) => <li key={key}>{t(`accessibility.limits.${key}`)}</li>)}</ul>
      <h2 className="h4">{t('accessibility.feedback_title')}</h2>
      <p>{t('accessibility.feedback')}</p>
      <p><a href={`mailto:${A11Y_EMAIL}`}>{t('accessibility.feedback_email', { email: A11Y_EMAIL })}</a></p>
      <p className="text-muted">{t('accessibility.enforcement')}</p>
    </article>
  );
}
