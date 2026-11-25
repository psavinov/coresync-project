import Header from './components/Header';
import Main from './components/Main';
import About from './components/About';
import Contact from './components/Contact';
import { ScrollProvider } from './context/ScrollContext';
import { AuthProvider } from './context/AuthContext';
import { CanvasProvider } from "./context/CanvasContext";
import ScrollHandler from './util/ScrollHandler';
import { lazy, Suspense, useState } from 'react';
import MyCoreSync from './canvas/MyCoreSync';
import { GoogleOAuthProvider } from '@react-oauth/google';
import { EmailVerificationBanner, NoticeArea, VerifyEmailLanding } from './components/EmailVerification';
import { PasswordResetLanding } from './components/PasswordReset';
import ReConsent from './components/ReConsent';
import { ThemeProvider } from './theme/ThemeContext';

// Dev-only review page for icons (I-09.11): http://localhost:3000/#icons
const IconPreview = import.meta.env.DEV ? lazy(() => import('./icons/IconPreview')) : null;

function App() {
  const [openCanvas, setOpenCanvas] = useState(false);

  return (
    <div className="App">
      <GoogleOAuthProvider
        clientId={import.meta.env.REACT_APP_GOOGLE_CLIENT_ID}
      >
        <AuthProvider>
          <ThemeProvider>
          <ScrollProvider>
            <ScrollHandler>
              <Header setOpenCanvas={setOpenCanvas} openCanvas={openCanvas} />
              <NoticeArea>
                <VerifyEmailLanding />
                <EmailVerificationBanner />
              </NoticeArea>
              <PasswordResetLanding />
              <ReConsent />
              {openCanvas && (
                <CanvasProvider>
                  <MyCoreSync setOpenCanvas={setOpenCanvas} />
                </CanvasProvider>
              )}

              {IconPreview && window.location.hash === '#icons' && (
                <Suspense fallback={null}><IconPreview /></Suspense>
              )}

              {!openCanvas && (
                <>
                  <Main setOpenCanvas={setOpenCanvas} />
                  <About />
                  <Contact />
                </>
              )}
            </ScrollHandler>
          </ScrollProvider>
          </ThemeProvider>
        </AuthProvider>
      </GoogleOAuthProvider>
    </div>
  );
}

export default App;
