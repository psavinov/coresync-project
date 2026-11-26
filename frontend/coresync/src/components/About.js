import { useTranslation } from 'react-i18next';
import Reveal from './common/Reveal';
import styles from '../landing/landing.module.css';

function About () {
  const { t } = useTranslation('landing');
  return (
    <section id="about" className={styles.about}>
      <Reveal className="container" effect="fade-up">
        <div className={`row ${styles.aboutContainer}`}>

          <div className={`pe-lg-5 pe-sm-1 col-lg-6 ${styles.content} order-lg-1 order-2 text-justify`}>
            <h2 className={styles.title}>{t('about.title')}</h2>
            <p>{t('about.p1')}</p>
            <p>{t('about.p2')}</p>
            <p>{t('about.p3')}</p>
          </div>

          <Reveal className={`col-lg-6 ${styles.background} order-lg-2 order-1`} effect="fade-left" delay={100} />
        </div>

      </Reveal>
    </section>
  )
}

export default About;