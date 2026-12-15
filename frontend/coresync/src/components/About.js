import { useTranslation } from 'react-i18next';
import { Link, useInRouterContext } from 'react-router-dom';
import { helpPath } from '../help/pages';
import Reveal from './common/Reveal';
import Icon from './common/Icon';
import Illustration from '../illustrations/Illustration';
import styles from '../landing/landing.module.css';

/** How it works in three steps (DS-17): values → goals → today, with the domain icons; the report closes the list. */
export const ABOUT_STEPS = [
  { key: 'values', icon: 'value' },
  { key: 'goals', icon: 'goal' },
  { key: 'actions', icon: 'today' },
];

function About () {
  const { t } = useTranslation('landing');
  const inRouter = useInRouterContext();
  return (
    <section id="about" className={styles.about} aria-labelledby="about-title">
      <Reveal className="container" effect="fade-up">
        <div className={`row align-items-center ${styles.aboutContainer}`}>

          <div className={`pe-lg-5 col-lg-7 ${styles.content} order-lg-1 order-2`}>
            <h2 id="about-title" className={styles.title}>{t('about.title')}</h2>
            <p className={styles.aboutLead}>{t('about.lead')}</p>
            <ol className={styles.aboutSteps}>
              {ABOUT_STEPS.map(({ key, icon }, index) => (
                <li key={key} className={styles.aboutStep} data-testid={`about-step-${key}`}>
                  <span className={styles.aboutStepIcon}><Icon name={icon} size={22} /></span>
                  <div>
                    <h3 className={styles.aboutStepTitle}>
                      <span className={styles.aboutStepNumber}>{index + 1}.</span> {t(`about.steps.${key}.title`)}
                    </h3>
                    <p>{t(`about.steps.${key}.text`)}</p>
                  </div>
                </li>
              ))}
            </ol>
            <p className={styles.aboutAfter}>
              <Icon name="report" className="me-2" /><strong>{t('about.steps.report.title')}.</strong> {t('about.steps.report.text')}
            </p>
            {/* B-121: the details (values, targets, check-ins, the score) live in the Help center: invite there */}
            <p className={styles.aboutHelp}>
              {t('about.help_text')}{' '}
              {inRouter
                ? <Link to={helpPath()} className={styles.aboutHelpLink}>{t('about.help_link')}<Icon name="chevron-right" className="ms-1" /></Link>
                : <a href={helpPath()} className={styles.aboutHelpLink}>{t('about.help_link')}<Icon name="chevron-right" className="ms-1" /></a>}
            </p>
          </div>

          {/* DS-17: the core-and-orbit art replaces the template's figure */}
          <Reveal className={`col-lg-5 ${styles.aboutArt} order-lg-2 order-1`} effect="fade-left" delay={100}>
            <Illustration name="values" />
          </Reveal>
        </div>

      </Reveal>
    </section>
  )
}

export default About;
