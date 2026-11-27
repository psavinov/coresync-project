import { GoogleOAuthProvider } from '@react-oauth/google';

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
  return <GoogleOAuthProvider clientId={clientId}>{children}</GoogleOAuthProvider>;
}
