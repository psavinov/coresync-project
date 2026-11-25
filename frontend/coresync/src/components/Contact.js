import Icon from './common/Icon';
import styles from '../landing/landing.module.css';
// Social profiles are linked only when configured (FE-16): no fake, unclickable "links".
export const SOCIAL_LINKS = [
  { network: 'twitter', label: 'CoreSync on X (Twitter)', url: import.meta.env.REACT_APP_SOCIAL_TWITTER },
  { network: 'facebook', label: 'CoreSync on Facebook', url: import.meta.env.REACT_APP_SOCIAL_FACEBOOK },
  { network: 'instagram', label: 'CoreSync on Instagram', url: import.meta.env.REACT_APP_SOCIAL_INSTAGRAM },
  { network: 'linkedin', label: 'CoreSync on LinkedIn', url: import.meta.env.REACT_APP_SOCIAL_LINKEDIN },
];

function Contact () {
  return (
    <section id="contact" className={styles.contact}>
      <div className="container">
        <div className={styles.sectionHeader}>
          <h3 className={styles.sectionTitle}>Contact</h3>
          <p className={styles.sectionDescription}>Any questions / proposals / complains? Let's get it touch!</p>
        </div>
      </div>

      <iframe title="CoreSync Location" src="https://www.google.com/maps/embed?pb=example" width="100%" height="380" style={{border:0}} allowFullScreen={true}></iframe>

      <div className="container mt-5">
        <div className="row">
            <div className={`${styles.info} justify-content-center d-flex align-items-center flex-column`}>
              <div>
                <Icon name="location" />
                <p>Example Street<br />Example City, 00000</p>
              </div>

              <div>
                <Icon name="email" />
                <p>info@coresync.me</p>
              </div>
            </div>

            <div className={`${styles.socialLinks} d-flex justify-content-center`}>
              {SOCIAL_LINKS.map(({ network, label, url }) => (url ? (
                <a key={network} className={`lnk ${network} mx-1`} href={url} target="_blank" rel="noopener noreferrer" aria-label={label}>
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