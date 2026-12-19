import { useId } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import Icon from './common/Icon';
import Button from 'react-bootstrap/Button';
import styles from '../landing/landing.module.css';
import { getCookieConsent, setCookieConsent, useCookieConsent } from '../privacy/cookieConsent';
import { LEGAL_ENTITY, formatAddress } from '../legal/entity';
// Social profiles are linked only when configured (FE-16): no fake, unclickable "links".
// Contact details are data, the same in every language: the entity and its address come from legal/entity.json.
export const CONTACT = { email: LEGAL_ENTITY.email, partnershipEmail: 'partnership@coresync.me' };
// I-14.17: the latest one-pager, copied from docs/ by `npm run sync:one-pager` and served by the web image.
export const ONE_PAGER_URL = '/docs/coresync-one-pager.pdf';
// The map and its link search for the configured address (the embed URL is the one Google's own ?output=embed redirects to).
const MAP_QUERY = encodeURIComponent(formatAddress());
const MAP_EMBED = `https://www.google.com/maps/embed?origin=mfe&pb=!1m2!2m1!1s${MAP_QUERY}`;
export const MAP_LINK = `https://www.google.com/maps/search/?api=1&query=${MAP_QUERY}`;

/** The Google Maps frame only with the visitor's consent to external media (SF-038/SF-039); until then a placeholder
 * that loads it on request (which records that consent) and a plain link. */
function ContactMap() {
  const { t } = useTranslation('landing');
  const consent = useCookieConsent();
  if (consent?.media) {
    return <iframe title={t('contact.map')} src={MAP_EMBED} width="100%" height="380" style={{ border: 0 }} allowFullScreen></iframe>;
  }
  const allow = () => setCookieConsent({ ...(getCookieConsent() || {}), media: true });
  return (
    <div className="d-flex flex-column align-items-center justify-content-center gap-2 text-center p-4 border-top border-bottom"
      style={{ minHeight: 380 }}>
      <p className="mb-0" style={{ maxWidth: '36rem' }}>{t('contact.map_consent')}</p>
      <div className="d-flex flex-wrap gap-2 justify-content-center">
        <Button variant="secondary" onClick={allow}>{t('contact.map_load')}</Button>
        <a className="btn btn-link" href={MAP_LINK} target="_blank" rel="noopener noreferrer">{t('contact.map_open')}</a>
      </div>
    </div>
  );
}

/** I-14.17: "Investors" (one-pager PDF) and "Integrations" (partnership email), side by side under the intro. */
function InvitationCards() {
  const { t } = useTranslation('landing');
  const hintId = useId();
  const onePager = (
    // eslint-disable-next-line jsx-a11y/anchor-has-content, jsx-a11y/control-has-associated-label -- <Trans> fills in the link text
    <a href={ONE_PAGER_URL} target="_blank" rel="noopener noreferrer" aria-describedby={hintId} />
  );
  return (
    <div className={styles.invitationCards}>
      <div className={styles.invitationCard}>
        <h3 className={styles.invitationTitle}><Icon name="trend-up" className={styles.contactIcon} />{t('contact.investors_title')}</h3>
        <p>
          <Trans t={t} i18nKey="contact.investors_text" components={{ anchor: onePager }} />
          {' '}<span id={hintId} className="visually-hidden">{t('contact.pdf_hint')}</span>
        </p>
      </div>
      <div className={styles.invitationCard}>
        <h3 className={styles.invitationTitle}><Icon name="category-relationships" className={styles.contactIcon} />{t('contact.integrations_title')}</h3>
        <p>
          {/* eslint-disable-next-line jsx-a11y/anchor-has-content, jsx-a11y/control-has-associated-label -- <Trans> fills in the link text */}
          <Trans t={t} i18nKey="contact.integrations_text" components={{ anchor: <a href={`mailto:${CONTACT.partnershipEmail}`} /> }} />
        </p>
      </div>
    </div>
  );
}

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
        <div className={styles.sectionIntro}>
          <h2 className={styles.sectionTitle}>{t('contact.title')}</h2>
          <p className={styles.sectionDescription}>{t('contact.intro')}</p>
        </div>
        <InvitationCards />
        <p className={styles.contactLocation}>{t('contact.location')}</p>
      </div>

      {/* The map keeps a margin on both sides (10% on wider screens) instead of running edge to edge. */}
      <div className={styles.contactMap}>
        <ContactMap />
      </div>

      <div className="container mt-5">
        {/* DS-17: entity, address and email as two small cards; the social row styles links and placeholders alike */}
        <div className={styles.contactCards}>
          <div className={styles.contactCard}>
            <Icon name="location" className={styles.contactIcon} />
            <p>{LEGAL_ENTITY.name}<br />{LEGAL_ENTITY.address.street}<br />{formatAddress({ ...LEGAL_ENTITY.address, street: '' })}</p>
          </div>
          <div className={styles.contactCard}>
            <Icon name="email" className={styles.contactIcon} />
            <p><a href={`mailto:${CONTACT.email}`}>{CONTACT.email}</a></p>
          </div>
        </div>

        <div className={styles.socialLinks}>
          {SOCIAL_LINKS.map(({ network, labelKey, url }) => (url ? (
            <a key={network} className={styles.social} href={url} target="_blank" rel="noopener noreferrer" aria-label={t(labelKey)}>
              <Icon name={network} />
            </a>
          ) : (
            <span key={network} className={styles.social} aria-hidden="true"><Icon name={network} /></span>
          )))}
        </div>
      </div>
    </section>
  );
}

export default Contact;