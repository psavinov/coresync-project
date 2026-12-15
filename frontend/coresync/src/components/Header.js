import { lazy, Suspense, useEffect, useState, useCallback, memo, useRef } from 'react';
import { Link, useInRouterContext, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useScroll } from '../context/ScrollContext';
import { useAuth } from '../context/AuthContext';
import Login from './Login';
import ProfileBar from './ProfileBar';
import Signup from './Signup';
import { OverlayTrigger } from 'react-bootstrap';
import InboxPopover, { INBOX_POPPER_CONFIG } from './InboxPopover';
import { useNotifications } from '../context/NotificationsContext';
import {
  clearAllAPICall, clearNotificationAPICall, clearReadAPICall, getInboxAPICall, getUnreadCountAPICall, markAllReadAPICall, markReadAPICall,
  restoreNotificationsAPICall,
} from '../util/api/inbox.api';
import Settings from './Settings';
import { clickable } from '../util/a11y';
import Icon from './common/Icon';
import Logo from './common/Logo';
import ThemeSwitcher from '../theme/ThemeSwitcher';
import { useTheme } from '../theme/ThemeContext';
import LanguageSelector from './LanguageSelector';
import styles from './Header.module.css';
import { HEADER_NAV, useVisibleNav } from './shell/navItems';
import { useSocialBadge } from '../context/useSocialBadge';
import CountBadge from './community/CountBadge';
import { routeKey } from '../routes/routeTitles';
import { openedFromInviteLink } from '../util/betaInvite';

// I-14.12: the feedback widget, loaded when first opened.
const FeedbackDialog = lazy(() => import('./support/FeedbackDialog'));

/** In-app primary nav (I-04.02): Today · Values · Report as real links; needs the router. */
function AppNavItems({ onNavigate }) {
  const { pathname } = useLocation();
  const { t } = useTranslation('common');
  const items = useVisibleNav(HEADER_NAV);
  const badge = useSocialBadge();
  return items.map((item) => {
    const active = item.match(pathname);
    const count = item.key === 'community' ? badge.total : 0;
    return (
      <li key={item.key}>
        <Link to={item.to} className={`cs-nav-item nav-link ${active ? "active" : ""}`} aria-current={active ? "page" : undefined}
          onClick={onNavigate}>{t(item.labelKey)}
          <CountBadge count={count} label={t('community.badge.total', { count })} className="ms-1" />
        </Link>
      </li>
    );
  });
}

/** B-119: the full desktop nav shows from here up; the menu toggle and the sheet are below it. */
export const DESKTOP_NAV_QUERY = '(min-width: 992px)';

const Header = memo(function Header({ setOpenCanvas, openCanvas, sectionToOpen, onOpenSettings, loginRequested, onLoginRequestHandled, goToLanding }) {
  const { scrollToElement, scrollRef, setTargetRef } = useScroll();
  const { profile, initializing, login, signup } = useAuth();
  const inRouter = useInRouterContext();
  const { t } = useTranslation('common');
  const { t: tAuth } = useTranslation('auth');
  const [localOpenSettings, setLocalOpenSettings] = useState(false);
  // Under the router /settings shows the dialog (I-04.01); standalone the header keeps it local.
  const setOpenSettings = useCallback((open) => {
    if (onOpenSettings) { if (open) onOpenSettings(); } else setLocalOpenSettings(open);
  }, [onOpenSettings]);
  const openSettings = !onOpenSettings && localOpenSettings;
  const [feedbackType, setFeedbackType] = useState(null);

  const [mobileNavBar, setMobileNavBar] = useState(false);
  // DI-006: the menu sheet never outlives a change of who is signed in or of the page underneath (logging in from the
  // phone menu used to leave it open over the app).
  const profileId = profile?._id ?? profile?.id ?? null;
  useEffect(() => { setMobileNavBar(false); }, [profileId, openCanvas]);
  // B-119: the sheet and its close cross exist below the desktop breakpoint only (Header.module.css, max-width 991px).
  // Widening the window past it while the sheet is open would leave the overlay up with no way to close it.
  useEffect(() => {
    if (!mobileNavBar || !window.matchMedia) return undefined;
    const desktop = window.matchMedia(DESKTOP_NAV_QUERY);
    const close = () => { if (desktop.matches) setMobileNavBar(false); };
    close();
    desktop.addEventListener?.('change', close);
    return () => desktop.removeEventListener?.('change', close);
  }, [mobileNavBar]);
  const [activeSection, setActiveSection] = useState(window.location.hash.replace(/^#/, '') || sectionToOpen || 'main');
  const [openLogin, setOpenLogin] = useState(false);
  const [openSignup, setOpenSignup] = useState(false);
  // BR-19: an invite link (`/?invite=CODE`) opens Sign up once the session check says nobody is logged in.
  const inviteOpened = useRef(false);
  useEffect(() => {
    if (inviteOpened.current || initializing || profile || !openedFromInviteLink()) return;
    inviteOpened.current = true;
    setOpenSignup(true);
  }, [initializing, profile]);
  // I-08.15: the bell is the notification inbox; the count is live over SSE (NotificationsProvider).
  const live = useNotifications();
  const [ownUnread, setOwnUnread] = useState(null);       // without a provider (tests, embedding)
  const unread = live.unread ?? ownUnread ?? 0;
  const [inbox, setInbox] = useState({ items: [], loading: false });
  const [inboxUndo, setInboxUndo] = useState(null);    // B-110: {batch, count} of the last clear, until the popover closes

  const userId = profile?._id;
  // Tokens rotate on every refresh; read the latest one without re-subscribing.
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;

  // Close the canvas when the user logs out (not on first render: the session may still be restoring).
  const hadProfile = useRef(false);
  useEffect(() => {
    if (profile) {
      hadProfile.current = true;
      return;
    }
    if (hadProfile.current) setOpenCanvas(false);
    hadProfile.current = false;
    setActiveSection("main");
    setInbox({ items: [], loading: false });
    setOwnUnread(null);
  }, [profile, setOpenCanvas]);

  // A guarded route sent an anonymous visitor here: offer the login dialog.
  useEffect(() => {
    if (!loginRequested || profile || initializing) return;
    setOpenLogin(true);
    onLoginRequestHandled?.();
  }, [loginRequested, profile, initializing, onLoginRequestHandled]);

  // Initial count when no live provider has one yet (the provider keeps it current over SSE / polling).
  useEffect(() => {
    if (!userId || live.unread !== null) return;
    getUnreadCountAPICall(userId, tokenRef.current, (data) => setOwnUnread(data?.unread ?? 0), () => {});
  }, [userId, live.unread]);

  const loadInbox = useCallback(() => {
    if (!userId) return;
    setInbox((prev) => ({ ...prev, loading: true }));
    getInboxAPICall(userId, tokenRef.current, {}, (data) => setInbox({ items: data?.items || [], loading: false }),
      () => setInbox((prev) => ({ ...prev, loading: false })));
  }, [userId]);

  // Live updates of the open list: new items on top, read state from other tabs / devices.
  useEffect(() => live.subscribe((event) => {
    if (event.event === 'notification.created') {
      setInbox((prev) => (prev.items.some((n) => n.id === event.data.id) ? prev : { ...prev, items: [event.data, ...prev.items] }));
      setOwnUnread((n) => (n ?? 0) + 1);
    } else if (event.event === 'notification.read') {
      const now = new Date().toISOString();
      setInbox((prev) => ({ ...prev, items: prev.items.map((n) => (n.id === event.data.id ? { ...n, read_at: n.read_at || now } : n)) }));
    } else if (event.event === 'notification.read_all') {
      const now = new Date().toISOString();
      setInbox((prev) => ({ ...prev, items: prev.items.map((n) => ({ ...n, read_at: n.read_at || now })) }));
    } else if (event.event === 'notification.cleared') {
      loadInbox();          // B-110: cleared or restored here or on another device: the server's list is the truth
    }
  }), [live, loadInbox]);

  // B-002: a link with #about / #pricing / #contact opens at that section, once.
  useEffect(() => {
    const hash = window.location.hash.replace(/^#/, '');
    if (hash) scrollToElement(hash);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // The section in view (from ScrollHandler) only moves the highlight; it never scrolls the page (B-002: that loop
  // fought the user's own scrolling).
  useEffect(() => {
    if (scrollRef) setActiveSection(scrollRef.getAttribute('id') || 'main');
  }, [scrollRef]);

  // Explicit navigation: highlight and scroll there. While the smooth scroll runs, ScrollHandler doesn't
  // re-highlight the sections passed on the way (targetRef).
  // Transparent only over the landing hero photo; everywhere else (app pages, accessibility, 404) the header is a solid
  // band, so its white text stays readable on light pages (found with B-001: the old canvas scrim used to hide this).
  // B-095: over the hero in both themes. Night: white text on the dark photo. Daylight: theme text over a soft fade of
  // the page colour (the pale photos have dark patches), instead of the solid band that covered the photo's top.
  const { resolved } = useTheme();
  const overHero = !openCanvas && activeSection === 'main' && routeKey(window.location.pathname) === 'landing';
  const heroClass = overHero ? (resolved === 'dark' ? styles.headerTransparent : styles.headerOverLight) : '';
  const scrollTimer = useRef(null);
  const scrollToRef = useCallback((section) => {
    if (openCanvas) {
      setOpenCanvas(false);
    } else if (goToLanding && routeKey(window.location.pathname) !== 'landing') {
      goToLanding();   // B-035: Help, Accessibility, 404… have no such section; scrollToElement waits for the landing
    }
    setTargetRef(section);
    setActiveSection(section);
    scrollToElement(section);
    clearTimeout(scrollTimer.current);
    scrollTimer.current = setTimeout(() => setTargetRef(null), 1000);
  }, [openCanvas, setOpenCanvas, goToLanding, setTargetRef, scrollToElement]);
  useEffect(() => () => clearTimeout(scrollTimer.current), []);

  const handleMenuClick = useCallback((clickHandler, closeNavBar) => {
    clickHandler();
    if (closeNavBar) {
      setMobileNavBar(false);
    }
  }, []);

  const setCount = (count) => { live.setUnread(count); setOwnUnread(count); };

  const openNotification = (item) => {
    if (!item.read_at) {
      markReadAPICall(userId, item.id, tokenRef.current, (data) => setCount(data?.unread ?? Math.max(0, unread - 1)), () => {});
      setInbox((prev) => ({ ...prev, items: prev.items.map((n) => (n.id === item.id ? { ...n, read_at: new Date().toISOString() } : n)) }));
    }
    document.body.click();                       // close the popover (rootClose); the item's link navigates
  };

  const markAllRead = () => {
    markAllReadAPICall(userId, tokenRef.current, () => setCount(0), () => {});
    setInbox((prev) => ({ ...prev, items: prev.items.map((n) => ({ ...n, read_at: n.read_at || new Date().toISOString() })) }));
  };

  // B-110: dismiss one row / clear the read ones, optimistically; the footer then offers Undo.
  const dismissNotification = (item) => {
    setInbox((prev) => ({ ...prev, items: prev.items.filter((n) => n.id !== item.id) }));
    clearNotificationAPICall(userId, item.id, tokenRef.current, (data) => {
      setCount(data?.unread ?? unread);
      setInboxUndo({ batch: data.batch, count: 0 });
    }, () => loadInbox());
  };

  const clearRead = () => {
    setInbox((prev) => ({ ...prev, items: prev.items.filter((n) => !n.read_at) }));
    clearReadAPICall(userId, tokenRef.current, (data) => {
      if (data?.batch) setInboxUndo({ batch: data.batch, count: data.cleared });
    }, () => loadInbox());
  };

  const clearAll = () => {
    setInbox((prev) => ({ ...prev, items: [] }));
    clearAllAPICall(userId, tokenRef.current, (data) => {
      setCount(data?.unread ?? 0);
      if (data?.batch) setInboxUndo({ batch: data.batch, count: data.cleared });
    }, () => loadInbox());
  };

  const undoClear = () => {
    const { batch } = inboxUndo || {};
    setInboxUndo(null);
    if (batch) restoreNotificationsAPICall(userId, batch, tokenRef.current, (data) => { setCount(data?.unread ?? unread); loadInbox(); }, () => loadInbox());
  };

  const handleSetOpenLogin = useCallback((isLogin, isSignup) => {
    setOpenLogin(isLogin);
    setOpenSignup(isSignup);
  }, []);

  const handleSetOpenSignup = useCallback((isSignup, isLogin) => {
    setOpenSignup(isSignup);
    setOpenLogin(isLogin);
  }, []);

  const navItem = (section, label) => (
    <li>
      <span
        className={`cs-nav-item nav-link cs-section-link ${!openCanvas && activeSection === section ? "active" : ""}`}
        data-hash={section}
        aria-current={!openCanvas && activeSection === section ? "page" : undefined}
        {...clickable(() => handleMenuClick(() => scrollToRef(section), true))}
      >{label}</span>
    </li>
  );

  return (
    <header id="header" className={`${styles.header} fixed-top d-flex d-print-none align-items-center ${heroClass} ${(!openCanvas && activeSection !== "main") ? styles.headerRaised : ""}`}>
      <div className="container d-flex justify-content-between align-items-center">

        <div id="logo" className={styles.logo}>
          <a href="/" className={styles.logoLink}>
          <Logo variant="mono" /></a>
        </div>

        <nav id="navbar" className={`${styles.topNav} ${styles.nav} navbar ${mobileNavBar ? styles.navOpen : ""}`} aria-label={t('nav.label')}>
          <ul className={styles.topNav}>
            {inRouter && openCanvas && profile ? (
              <AppNavItems onNavigate={() => setMobileNavBar(false)} />
            ) : (
              <>
                {navItem("main", t('nav.home'))}
                {navItem("about", t('nav.about'))}
                {navItem("pricing", t('nav.pricing'))}
                {navItem("contact", t('nav.contact'))}
              </>
            )}
            {/* B-108: language next to the theme, after the page links: one order for the desktop bar, the mobile sheet and
                the keyboard (it used to top the mobile sheet while CSS `order` moved it on desktop only). */}
            <li className={styles.langItem}><LanguageSelector /></li>
            <li className={styles.themeItem}><ThemeSwitcher /></li>

            {!profile && !initializing && (
              <>
                <li className={styles.authItem}><span className={`cs-nav-item ${mobileNavBar ? "nav-link" : `btn ${styles.btnTop} ${styles.btnTopGhost} ms-2`}`} {...clickable(() => handleMenuClick(() => setOpenLogin(true), true))}>{tAuth('login.open')}</span></li>
                <li className={styles.authItem}><span className={`cs-nav-item ${mobileNavBar ? "nav-link" : `btn btn-primary ${styles.btnTop} ms-2`}`} {...clickable(() => handleMenuClick(() => setOpenSignup(true), true))}>{tAuth('signup.open')}</span></li>
              </>
            )}

            {profile && <li className={styles.authItem}><ProfileBar setOpenCanvas={setOpenCanvas} handleMenuClick={handleMenuClick} setOpenSettings={setOpenSettings} onFeedback={setFeedbackType} inSheet={mobileNavBar} /></li>}
          </ul>
          {/* Dialogs live outside the list: a <ul> may only contain <li> (I-04.21). */}
          {!profile && openLogin && <Login setOpenLogin={handleSetOpenLogin} login={login} />}
          {!profile && openSignup && <Signup setOpenSignup={handleSetOpenSignup} signup={signup} />}

          <Icon
            name={mobileNavBar ? "close" : "menu"}
            className={styles.menuToggle}
            aria-expanded={mobileNavBar}
            {...clickable(() => setMobileNavBar((prev) => !prev), mobileNavBar ? t('nav.menu_close') : t('nav.menu_open'))}
          />

          {profile && (
            <OverlayTrigger
              placement="bottom"
              trigger="click"
              rootClose
              popperConfig={INBOX_POPPER_CONFIG}
              overlay={<InboxPopover items={inbox.items} loading={inbox.loading} unread={unread} inRouter={inRouter}
                onOpen={openNotification} onMarkAll={markAllRead} onDismiss={dismissNotification} onClearRead={clearRead} onClearAll={clearAll}
                undo={inboxUndo} onUndo={undoClear} />}
              onToggle={(show) => { if (show) loadInbox(); else setInboxUndo(null); }}
            >
              <button
                type="button"
                className={`btn btn-link p-0 mx-2 ${styles.notificationsIcon} position-relative ${mobileNavBar ? "d-none" : "d-inline"}`}
                aria-haspopup="dialog"
                aria-label={unread ? t('notifications.bell_count', { count: unread }) : t('notifications.bell')}
              >
                <Icon name="bell" />

                {unread > 0 && (
                  <div className={`${styles.notificationCount} position-absolute top-0 start-100 translate-middle rounded-circle bg-danger`}>
                    <Icon name="info" />
                  </div>
                )}
              </button>
            </OverlayTrigger>
          )}
        </nav>
      </div>

      {openSettings && (
        <Settings setOpenSettings={setOpenSettings}/>
      )}
      {feedbackType && profile && (
        <Suspense fallback={null}>
          <FeedbackDialog initialType={feedbackType} onClose={() => setFeedbackType(null)} />
        </Suspense>
      )}
    </header>
  );
});

export default Header;
