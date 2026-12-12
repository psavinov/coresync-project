import { useTranslation } from 'react-i18next';
import Reveal from './common/Reveal';
import Icon from './common/Icon';
import styles from '../landing/landing.module.css';

/** The four steps of the product, in order (B-046): values → goals → daily actions → report. */
export const ABOUT_STEPS = [
  { key: 'values', icon: 'heart' },
  { key: 'goals', icon: 'goals' },
  { key: 'actions', icon: 'calendar-check' },
  { key: 'report', icon: 'report' },
];

function About () {
  const { t } = useTranslation('landing');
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
          </div>

          <Reveal className={`col-lg-5 ${styles.background} order-lg-2 order-1`} effect="fade-left" delay={100} />
        </div>

      </Reveal>
    </section>
  )
}

export default About;
