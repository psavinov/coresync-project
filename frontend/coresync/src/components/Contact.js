// Social profiles are linked only when configured (FE-16): no fake, unclickable "links".
export const SOCIAL_LINKS = [
  { network: 'twitter', label: 'CoreSync on X (Twitter)', url: import.meta.env.REACT_APP_SOCIAL_TWITTER },
  { network: 'facebook', label: 'CoreSync on Facebook', url: import.meta.env.REACT_APP_SOCIAL_FACEBOOK },
  { network: 'instagram', label: 'CoreSync on Instagram', url: import.meta.env.REACT_APP_SOCIAL_INSTAGRAM },
  { network: 'linkedin', label: 'CoreSync on LinkedIn', url: import.meta.env.REACT_APP_SOCIAL_LINKEDIN },
];

function Contact () {
  return (
    <section id="contact">
      <div className="container">
        <div className="section-header">
          <h3 className="section-title">Contact</h3>
          <p className="section-description">Any questions / proposals / complains? Let's get it touch!</p>
        </div>
      </div>

      <iframe title="CoreSync Location" src="https://www.google.com/maps/embed?pb=example" width="100%" height="380" style={{border:0}} allowFullScreen={true}></iframe>

      <div className="container mt-5">
        <div className="row">
            <div className="info justify-content-center d-flex align-items-center flex-column">
              <div>
                <i className="bi bi-geo-alt" aria-hidden="true"></i>
                <p>Example Street<br />Example City, 00000</p>
              </div>

              <div>
                <i className="bi bi-envelope" aria-hidden="true"></i>
                <p>info@coresync.me</p>
              </div>
            </div>

            <div className="social-links d-flex justify-content-center">
              {SOCIAL_LINKS.map(({ network, label, url }) => (url ? (
                <a key={network} className={`lnk ${network} mx-1`} href={url} target="_blank" rel="noopener noreferrer" aria-label={label}>
                  <i className={`bi bi-${network}`} aria-hidden="true"></i>
                </a>
              ) : (
                <span key={network} className={`${network} mx-1`} aria-hidden="true"><i className={`bi bi-${network}`}></i></span>
              )))}
            </div>

          </div>
      </div>
    </section>
  );
}

export default Contact;