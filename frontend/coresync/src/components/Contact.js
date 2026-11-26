import { useTranslation } from 'react-i18next';
import Icon from './common/Icon';
import styles from '../landing/landing.module.css';
// Social profiles are linked only when configured (FE-16): no fake, unclickable "links".
// Contact details are data, the same in every language.
export const CONTACT = { street: 'Example Street', city: 'Example City, 00000', email: 'info@coresync.me' };

export const SOCIAL_LINKS = [
  { network: 'twitter', labelKey: 'contact.twitter', url: import.meta.env.REACT_APP_SOCIAL_TWITTER },
  { network: 'facebook', labelKey: 'contact.facebook', url: import.meta.env.REACT_APP_SOCIAL_FACEBOOK },
  { network: 'instagram', labelKey: 'contact.instagram', url: import.meta.env.REACT_APP_SOCIAL_INSTAGRAM },
  { network: 'linkedin', labelKey: 'contact.linkedin', url: import.meta.env.REACT_APP_SOCIAL_LINKEDIN },
];

function Contact () {
  const { t } = useTranslation('landing');
  return (
    <section id="contact" className={styles.contact}>
      <div className="container">
        <div className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>{t('contact.title')}</h2>
          <p className={styles.sectionDescription}>{t('contact.intro')}</p>
        </div>
      </div>

      <iframe title={t('contact.map')} src="https://www.google.com/maps/embed?pb=example" width="100%" height="380" style={{border:0}} allowFullScreen={true}></iframe>

      <div className="container mt-5">
        <div className="row">
            <div className={`${styles.info} justify-content-center d-flex align-items-center flex-column`}>
              <div>
                <Icon name="location" />
                <p>{CONTACT.street}<br />{CONTACT.city}</p>
              </div>

              <div>
                <Icon name="email" />
                <p>{CONTACT.email}</p>
              </div>
            </div>

            <div className={`${styles.socialLinks} d-flex justify-content-center`}>
              {SOCIAL_LINKS.map(({ network, labelKey, url }) => (url ? (
                <a key={network} className={`lnk ${network} mx-1`} href={url} target="_blank" rel="noopener noreferrer" aria-label={t(labelKey)}>
                  <Icon name={network} />
                </a>
              ) : (
                <span key={network} className={`${network} mx-1`} aria-hidden="true"><Icon name={network} /></span>
              )))}
            </div>

          </div>
      </div>
    </section>
  );
}

export default Contact;