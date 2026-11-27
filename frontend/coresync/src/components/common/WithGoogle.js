import { GoogleOAuthProvider } from '@react-oauth/google';

/**
 * Google Identity Services only where they're used (I-04.26): the sign-in buttons and the action editor's calendar
 * option. The provider injects Google's ~100 kB client script when it mounts, so wrapping the whole app loaded it on
 * every page.
 */
export default function WithGoogle({ children }) {
  return <GoogleOAuthProvider clientId={import.meta.env.REACT_APP_GOOGLE_CLIENT_ID}>{children}</GoogleOAuthProvider>;
}
