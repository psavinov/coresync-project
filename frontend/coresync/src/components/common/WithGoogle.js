import { GoogleOAuthProvider } from '@react-oauth/google';

/** Id of the <style> Google's client script injects for its button unless an element with that id already exists. */
export const GSI_STYLE_ID = 'googleidentityservice_button_styles';

/**
 * B-032: the GSI client injects an inline <style> (button CSS for non-iframe rendering), which our CSP blocks — a
 * console error and a CSP report on every sign-in screen. The rendered button lives in Google's iframe with its own
 * styles (identical with or without that CSS), and accounts.google.com/gsi/style is still loaded. So take the id
 * with an inert, empty <meta> before the script runs: Google skips the injection, the CSP stays free of inline styles.
 */
export function reserveGsiStyleSlot(doc = document) {
  if (doc.getElementById(GSI_STYLE_ID)) return;
  const placeholder = doc.createElement('meta');
  placeholder.id = GSI_STYLE_ID;
  doc.head.appendChild(placeholder);
}

/** The Google OAuth client id this build was made with ('' when none is configured). */
export const googleClientId = () => import.meta.env.REACT_APP_GOOGLE_CLIENT_ID || '';

/**
 * Google Identity Services only where they're used (I-04.26): the sign-in buttons and the action editor's calendar
 * option. The provider injects Google's ~100 kB client script when it mounts, so wrapping the whole app loaded it on
 * every page. Without a configured client id it renders nothing: Google's library throws "Missing required
 * parameter client_id." and would take the surrounding screen down (B-004).
 */
export default function WithGoogle({ children }) {
  const clientId = googleClientId();
  if (!clientId) return null;
  reserveGsiStyleSlot();   // idempotent; must precede the provider's script injection (its effect runs after render)
  return <GoogleOAuthProvider clientId={clientId}>{children}</GoogleOAuthProvider>;
}
