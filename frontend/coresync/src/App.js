import { lazy, Suspense, useCallback, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import ErrorBoundary from './components/common/ErrorBoundary';
import './i18n';   // translation layer first (I-01.03)
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import Header from './components/Header';
import { ScrollProvider } from './context/ScrollContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { NotificationsProvider } from './context/NotificationsContext';
import NotificationToasts from './components/NotificationToasts';
import ScrollHandler from './util/ScrollHandler';
import {
  CANCEL_EMAIL_CHANGE_PATH, CONFIRM_EMAIL_PATH, EmailVerificationBanner, NoticeArea, VerifyEmailLanding, VERIFY_PATH,
} from './components/EmailVerification';
import StaffMfaBanner from './components/StaffMfaBanner';
import { FORGOT_PATH, PasswordResetLanding, RESET_PATH } from './components/PasswordReset';
import ReConsent from './components/ReConsent';
import { ThemeProvider } from './theme/ThemeContext';
import RequireAuth from './routes/RequireAuth';
import LoginLink from './routes/LoginLink';
import Skeleton from './components/common/Skeleton';
import Footer from './components/Footer';
import CookieConsent from './components/CookieConsent';
import FeedbackProvider from './components/feedback/FeedbackProvider';
import SkipLink, { MAIN_ID } from './components/shell/SkipLink';
import shellStyles from './components/shell/Shell.module.css';
import { documentTitle, routeKey, useDocumentTitle } from './routes/routeTitles';
import { HintsProvider } from './hints/HintsProvider';

// Route components load on demand (I-04.01): the landing page doesn't download the canvas and vice versa.
const Landing = lazy(() => import('./routes/Landing'));
const CanvasRoute = lazy(() => import('./routes/CanvasRoute'));
const Accessibility = lazy(() => import('./routes/Accessibility'));
const Help = lazy(() => import('./routes/Help'));
const WhatsNew = lazy(() => import('./routes/WhatsNew'));
const Legal = lazy(() => import('./routes/Legal'));
const AdminKpis = lazy(() => import('./routes/AdminKpis'));
const PricingPage = lazy(() => import('./billing/PricingPage'));
const CheckoutSuccess = lazy(() => import('./billing/CheckoutSuccess'));
const NotFound = lazy(() => import('./routes/NotFound'));
// Dev-only review page for icons (I-09.11): http://localhost:3000/#icons
const IconPreview = import.meta.env.DEV ? lazy(() => import('./icons/IconPreview')) : null;
// Design gallery (DS-09): /dev/design on the dev server and in builds made with VITE_DESIGN_GALLERY=1 (visual suite).
const DesignGallery = import.meta.env.DEV || import.meta.env.VITE_DESIGN_GALLERY === '1'
  ? lazy(() => import('./design/DesignGallery')) : null;

// Signed-in app pages: the header shows the app nav there (B-080: admin pages too).
const IN_APP = /^\/(app|settings|admin)(\/|$)/;

/** Everything inside the router: the URL decides between the landing page and the app (plans/04 §4.2). */
export function AppShell() {
  const location = useLocation();
  const { t } = useTranslation('common');   // re-renders on a language change, so titles follow it
  const navigate = useNavigate();
  const openCanvas = IN_APP.test(location.pathname);
  // Components written before the router still call setOpenCanvas(true|false); it now navigates.
  const setOpenCanvas = useCallback((open) => {
    const inApp = IN_APP.test(window.location.pathname);
    if (open && !inApp) navigate('/app');
    if (!open && inApp) navigate('/');
  }, [navigate]);
  const openSettings = useCallback(() => navigate('/settings'), [navigate]);
  // B-047: logging in on the landing page opens the app (Today), where the app nav (incl. Community) lives.
  // Only a sign-in during this visit: a restored session on page load stays wherever the URL says.
  const { profile, initializing } = useAuth();
  const signedIn = initializing ? null : Boolean(profile);
  const wasSignedIn = useRef(null);
  useEffect(() => {
    if (signedIn === null) return;
    if (wasSignedIn.current === false && signedIn && window.location.pathname === '/') navigate('/app');
    wasSignedIn.current = signedIn;
  }, [signedIn, navigate]);
  // B-035: Home · About · Contact are landing sections; from /help, /accessibility, 404… go back to the landing first.
  const goToLanding = useCallback(() => navigate('/'), [navigate]);
  // DI-004: the login request (`state.login`, from /?login=1 or a guarded route) is used once: when the dialog opens it's
  // dropped from the history entry, so a reload or Back doesn't open the dialog again.
  const clearLoginRequest = useCallback(() => {
    const { login, ...rest } = location.state || {};   // eslint-disable-line no-unused-vars
    navigate(`${location.pathname}${location.search}${location.hash}`, { replace: true, state: Object.keys(rest).length ? rest : null });
  }, [navigate, location.pathname, location.search, location.hash, location.state]);
  // Value and goal pages name the item, so CanvasRoute titles those once the data is in (I-04.03).
  const titledHere = !['value', 'goal'].includes(routeKey(location.pathname));
  useDocumentTitle(titledHere ? documentTitle(location.pathname, {}, t) : null);

  const app = (element) => <RequireAuth>{element}</RequireAuth>;
  const canvas = <CanvasRoute />;
  const landing = <Landing setOpenCanvas={setOpenCanvas} />;

  return (
    <HintsProvider>
    <ScrollProvider>
      <ScrollHandler>
        <SkipLink />
        <LoginLink />
        <Header setOpenCanvas={setOpenCanvas} openCanvas={openCanvas} onOpenSettings={openSettings} goToLanding={goToLanding}
          loginRequested={!!location.state?.login} onLoginRequestHandled={clearLoginRequest} />
        <PasswordResetLanding />
        <ReConsent />
        <NotificationToasts />
        <main id={MAIN_ID} tabIndex={-1} className={shellStyles.main}>
          <NoticeArea>
            <VerifyEmailLanding />
            <EmailVerificationBanner />
            <StaffMfaBanner />
          </NoticeArea>
          {IconPreview && location.hash === '#icons' && <Suspense fallback={null}><IconPreview /></Suspense>}
          <ErrorBoundary>
          <Suspense fallback={null}>
            <Routes>
              <Route path="/" element={landing} />
              {/* Links from emails land on these paths; the landing components above handle them. */}
              <Route path={VERIFY_PATH} element={landing} />
              <Route path={CONFIRM_EMAIL_PATH} element={landing} />
              <Route path={CANCEL_EMAIL_CHANGE_PATH} element={landing} />
              <Route path={RESET_PATH} element={landing} />
              <Route path={FORGOT_PATH} element={landing} />
              <Route path="/app" element={app(canvas)} />
              <Route path="/app/values" element={app(canvas)} />
              <Route path="/app/values/:valueId" element={app(canvas)} />
              <Route path="/app/goals/:goalId" element={app(canvas)} />
              <Route path="/app/report" element={app(canvas)} />
              <Route path="/app/report/history" element={app(canvas)} />
              <Route path="/app/report/compare" element={app(canvas)} />
              <Route path="/app/report/:reportId" element={app(canvas)} />
              <Route path="/app/report/:reportId/recap" element={app(canvas)} />
              <Route path="/app/review" element={app(canvas)} />
              <Route path="/app/map" element={app(canvas)} />
              <Route path="/app/welcome" element={app(canvas)} />
              <Route path="/app/community" element={app(<CanvasRoute community />)} />
              <Route path="/app/community/invites" element={app(<CanvasRoute community />)} />
              <Route path="/app/community/contacts" element={app(<CanvasRoute community />)} />
              <Route path="/app/community/chat/:conversationId" element={app(<CanvasRoute community />)} />
              <Route path="/settings/*" element={app(<CanvasRoute settings />)} />
              <Route path="/pricing" element={<PricingPage />} />
              <Route path="/billing/success" element={app(<CheckoutSuccess />)} />
              <Route path="/accessibility" element={<Accessibility />} />
              <Route path="/help" element={<Help />} />
              <Route path="/help/:slug" element={<Help />} />
              <Route path="/whats-new" element={<WhatsNew />} />
              <Route path="/privacy" element={<Legal doc="privacy" />} />
              <Route path="/terms" element={<Legal doc="terms" />} />
              <Route path="/cookies" element={<Legal doc="cookies" />} />
              <Route path="/admin/kpis" element={app(<AdminKpis />)} />
              {DesignGallery && <Route path="/dev/design" element={<DesignGallery />} />}
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
          </ErrorBoundary>
        </main>
        <Footer />
        <CookieConsent />
      </ScrollHandler>
    </ScrollProvider>
    </HintsProvider>
  );
}

/** Shown only while translations load (plain text: the catalogue isn't there yet); a skeleton, not a spinner (I-04.16). */
function LoadingScreen() {
  // eslint-disable-next-line i18next/no-literal-string -- shown before any catalogue has loaded
  return <Skeleton kind="grid" label="Loading…" />;
}

function App() {
  return (
    <div className="App">
        <AuthProvider>
          <NotificationsProvider>
            <ThemeProvider>
              <FeedbackProvider>
                {/* While a language's first namespace downloads (I-01.03). */}
                <Suspense fallback={<LoadingScreen />}>
                  <BrowserRouter>
                    <AppShell />
                  </BrowserRouter>
                </Suspense>
              </FeedbackProvider>
            </ThemeProvider>
          </NotificationsProvider>
        </AuthProvider>
    </div>
  );
}

export default App;
