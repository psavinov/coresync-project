import EmailBanner from './EmailBanner';
import OfflineBanner from './OfflineBanner';
import InstallPrompt from './InstallPrompt';
import PushOffer from './PushOffer';
import MicroSurvey from '../survey/MicroSurvey';
import styles from './Shell.module.css';

/**
 * B-092/B-093: the app's banners (bounced email, offline, browser notifications, install, the in-app survey) at the top of the page's own
 * scrolling area, so they start below the fixed header, clear of the values sidebar, and scroll away with the page.
 * Drawn in the shell's plain flow they sat under the header and the sidebar.
 */
export default function ShellBanners({ survey = true }) {
  return (
    <div className={styles.banners}>
      <EmailBanner />
      <OfflineBanner />
      <PushOffer />
      <InstallPrompt />
      {survey && <MicroSurvey context="app" />}
    </div>
  );
}
