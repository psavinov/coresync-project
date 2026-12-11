import { useTranslation } from 'react-i18next';
import Reveal from './common/Reveal';
import styles from '../landing/landing.module.css';

/** Monthly list prices in US dollars (B-045). The same numbers as the investor deck and the 2027 P&L; billing
 * isn't live yet, so they are shown, not charged. */
export const PLAN_PRICES = { free: 0, advanced: 2.99, premium: 7.99 };
export const PLANS = ['free', 'advanced', 'premium'];

export function formatPrice(amount, language) {
  return new Intl.NumberFormat(language || 'en', {
    style: 'currency', currency: 'USD', minimumFractionDigits: amount % 1 ? 2 : 0, maximumFractionDigits: 2,
  }).format(amount);
}

function Pricing () {
  const { t, i18n } = useTranslation('landing');
  return (
    <section id="pricing" className={styles.pricing} aria-labelledby="pricing-title">
      <div className="container">
        <div className={styles.sectionHeader}>
          <h2 id="pricing-title" className={styles.sectionTitle}>{t('pricing.title')}</h2>
          <p className={styles.sectionDescription}>{t('pricing.intro')}</p>
        </div>
        <div className="row g-4 justify-content-center">
          {PLANS.map((plan, index) => (
            <Reveal key={plan} className="col-md-6 col-lg-4" effect="fade-up" delay={index * 100}>
              <article className={styles.planCard} aria-labelledby={`plan-${plan}`} data-testid={`plan-${plan}`}>
                <h3 id={`plan-${plan}`} className={styles.planName}>{t(`pricing.plans.${plan}.name`)}</h3>
                <p className={styles.planPrice}>
                  <span className={styles.planAmount}>{formatPrice(PLAN_PRICES[plan], i18n.resolvedLanguage)}</span>
                  <span className={styles.planPeriod}>{t('pricing.per_month')}</span>
                </p>
                <p className={styles.planSummary}>{t(`pricing.plans.${plan}.summary`)}</p>
                <ul className={styles.planFeatures}>
                  {Object.entries(t(`pricing.plans.${plan}.features`, { returnObjects: true })).map(([key, feature]) => <li key={key}>{feature}</li>)}
                </ul>
              </article>
            </Reveal>
          ))}
        </div>
        <p className={styles.pricingNote}>{t('pricing.note')}</p>
      </div>
    </section>
  );
}

export default Pricing;
