import { useEffect, useState, useCallback, memo, forwardRef, useRef } from 'react';
import { Link, useInRouterContext, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useScroll } from '../context/ScrollContext';
import { useAuth } from '../context/AuthContext';
import Login from './Login';
import ProfileBar from './ProfileBar';
import Signup from './Signup';
import { OverlayTrigger, Popover, Table, Tooltip } from 'react-bootstrap';
import { getNotificationsAPICall, setNotificationModeAPICall } from '../util/api/notification.api';
import Settings from './Settings';
import { clickable } from '../util/a11y';
import Icon from './common/Icon';
import Logo from './common/Logo';
import ThemeSwitcher from '../theme/ThemeSwitcher';
import LanguageSelector from './LanguageSelector';
import styles from './Header.module.css';
import { HEADER_NAV } from './shell/navItems';
import { useConfirm, useToast } from './feedback/FeedbackProvider';
import { checkInAPICall, undoCheckInAPICall } from '../util/api/actionLog.api';
import { formatIsoDay } from '../util/dates';

const DAY_CHECK_INTERVAL = 60 * 1000;

const todayKey = () => new Date().toDateString();

// Defined once at module level (FE-09): a component created inside render remounts every time.
// forwardRef + prop spreading lets OverlayTrigger position the popover.
const NotificationsPopover = forwardRef(function NotificationsPopover({ notifications, onCheckIn, onPause, onStop, ...popoverProps }, ref) {
  const { t } = useTranslation();
  return (
    <Popover id="popover-notifications" className={styles.popoverNotifications} ref={ref} {...popoverProps}>
      <Popover.Header as="h2" className="text-center">{t('notifications.title')}</Popover.Header>
      <Popover.Body>
        {notifications.length > 0 && (
          <Table striped hover>
            <tbody>
              {notifications.map((notification) => (
                <tr key={notification._id} className="notification-item align-middle">
                  <td>{notification.summary}</td>
                  <td className="d-flex">
                    <button type="button" className={`btn btn-sm btn-success me-1 ${styles.checkInButton}`}
                      aria-label={t('notifications.done_named', { summary: notification.summary })} onClick={() => onCheckIn(notification, 'done')}>
                      <Icon name="checkmark" /><span className="ms-1">{t('notifications.done')}</span>
                    </button>
                    <button type="button" className={`btn btn-sm btn-outline-secondary me-2 ${styles.checkInButton}`}
                      aria-label={t('notifications.skipped_named', { summary: notification.summary })} onClick={() => onCheckIn(notification, 'skipped')}>
                      {t('notifications.skipped')}
                    </button>
                    <OverlayTrigger delay={300} overlay={<Tooltip id={`${notification._id}_pause_tt`}>{t('notifications.skip_today')}</Tooltip>}>
                      <Icon name="pause" className={styles.notificationHandler}
                        {...clickable(() => onPause(notification), t('notifications.skip_today_named', { summary: notification.summary }))} />
                    </OverlayTrigger>
                    <OverlayTrigger delay={300} overlay={<Tooltip id={`${notification._id}_disable_tt`}>{t('notifications.stop')}</Tooltip>}>
                      <Icon name="bell-off" className={styles.notificationHandler}
                        {...clickable(() => onStop(notification), t('notifications.stop_named', { summary: notification.summary }))} />
                    </OverlayTrigger>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}

        {!notifications.length && (
          <p className="text-center m-auto">{t('notifications.empty')}</p>
        )}
      </Popover.Body>
    </Popover>
  );
});

/** In-app primary nav (I-04.02): Today · Values · Report as real links; needs the router. */
function AppNavItems({ onNavigate }) {
  const { pathname } = useLocation();
  const { t } = useTranslation();
  return HEADER_NAV.map((item) => {
    const active = item.match(pathname);
    return (
      <li key={item.key}>
        <Link to={item.to} className={`lnk nav-link ${active ? "active" : ""}`} aria-current={active ? "page" : undefined}
          onClick={onNavigate}>{t(item.labelKey)}</Link>
      </li>
    );
  });
}

const Header = memo(function Header({ setOpenCanvas, openCanvas, sectionToOpen, onOpenSettings, loginRequested }) {
  const { scrollToElement, scrollRef, setTargetRef } = useScroll();
  const { profile, initializing, login, signup } = useAuth();
  const inRouter = useInRouterContext();
  const { t } = useTranslation();
  const { t: tAuth } = useTranslation('auth');
  const confirm = useConfirm();
  const toast = useToast();
  const [localOpenSettings, setLocalOpenSettings] = useState(false);
  // Under the router /settings shows the dialog (I-04.01); standalone the header keeps it local.
  const setOpenSettings = useCallback((open) => {
    if (onOpenSettings) { if (open) onOpenSettings(); } else setLocalOpenSettings(open);
  }, [onOpenSettings]);
  const openSettings = !onOpenSettings && localOpenSettings;

  const [mobileNavBar, setMobileNavBar] = useState(false);
  const [activeSection, setActiveSection] = useState(window.location.hash || sectionToOpen || 'main');
  const [openLogin, setOpenLogin] = useState(false);
  const [openSignup, setOpenSignup] = useState(false);
  const [notifications, setNotifications] = useState([]);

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
    setNotifications([]);
  }, [profile, setOpenCanvas]);

  // A guarded route sent an anonymous visitor here: offer the login dialog.
  useEffect(() => {
    if (loginRequested && !profile && !initializing) setOpenLogin(true);
  }, [loginRequested, profile, initializing]);

  const loadNotifications = useCallback(() => {
    if (!userId || !tokenRef.current) return;
    getNotificationsAPICall(userId, tokenRef.current, (response) => setNotifications(response || []), () => {});
  }, [userId]);

  // Load on login, then whenever the tab regains focus or the day changes (FE-09).
  useEffect(() => {
    if (!userId) return undefined;
    loadNotifications();
    let day = todayKey();
    const interval = setInterval(() => {
      if (todayKey() !== day) {
        day = todayKey();
        loadNotifications();
      }
    }, DAY_CHECK_INTERVAL);
    window.addEventListener('focus', loadNotifications);
    return () => {
      clearInterval(interval);
      window.removeEventListener('focus', loadNotifications);
    };
  }, [userId, loadNotifications]);

  // Effect to scroll to active section
  useEffect(() => {
    if (activeSection) {
      scrollToElement(activeSection);
    }
  }, [activeSection, scrollToElement]);

  // Effect to update active section based on scroll position
  useEffect(() => {
    if (scrollRef) {
      const newSection = scrollRef.getAttribute("id") || "main";
      if (newSection !== activeSection) {
        setActiveSection(newSection);
      }

      // Clear target ref after a delay
      const timeoutId = setTimeout(() => setTargetRef(null), 1000);
      return () => clearTimeout(timeoutId);
    }
  }, [scrollRef, setTargetRef, activeSection]);

  const scrollToRef = useCallback((section) => {
    if (openCanvas) {
      setOpenCanvas(false);
    }
    setTargetRef(section);
    setActiveSection(section);
  }, [openCanvas, setOpenCanvas, setTargetRef]);

  const handleMenuClick = useCallback((clickHandler, closeNavBar) => {
    clickHandler();
    if (closeNavBar) {
      setMobileNavBar(false);
    }
  }, []);

  const removeNotification = (notification) =>
    setNotifications((prev) => prev.filter((n) => n._id !== notification._id));

  // I-02.03: Done / Skip check-ins. Optimistic: the item leaves the list at once and comes back if saving fails;
  // the toast offers Undo (deletes the log and reloads the due list).
  const handleCheckIn = (notification, status) => {
    const today = formatIsoDay(new Date());
    removeNotification(notification);
    checkInAPICall(profile._id, notification._id, today, status, profile.token, () => {
      const undo = (done, fail) => undoCheckInAPICall(profile._id, notification._id, today, tokenRef.current,
        () => { loadNotifications(); done(); }, fail);
      toast.undoable(t(status === 'done' ? 'notifications.checked_done' : 'notifications.checked_skipped',
        { summary: notification.summary }), undo);
    }, (error) => {
      setNotifications((prev) => (prev.some((n) => n._id === notification._id) ? prev : [...prev, notification]));
      toast.error(error, t('notifications.check_in_failed'));
    });
  };

  const handlePauseNotification = (notification) => {
    setNotificationModeAPICall(profile._id, notification._id, 1, profile.token, () => removeNotification(notification), () => {});
  };

  const handleStopNotification = async (notification) => {
    const ok = await confirm({
      title: t('notifications.stop_confirm.title'),
      message: t('notifications.stop_confirm.body', { summary: notification.summary }),
      confirmLabel: t('notifications.stop_confirm.confirm'),
      cancelLabel: t('action.cancel'),
      danger: true,
    });
    if (ok) {
      setNotificationModeAPICall(profile._id, notification._id, 2, profile.token, () => removeNotification(notification), () => {});
    }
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
        className={`lnk nav-link scrollto ${!openCanvas && activeSection === section ? "active" : ""}`}
        data-hash={section}
        aria-current={!openCanvas && activeSection === section ? "page" : undefined}
        {...clickable(() => handleMenuClick(() => scrollToRef(section), true))}
      >{label}</span>
    </li>
  );

  return (
    <header id="header" className={`${styles.header} fixed-top d-flex align-items-center ${styles.headerTransparent} ${(!openCanvas && activeSection !== "main") ? styles.headerScrolled : ""}`}>
      <div className="container d-flex justify-content-between align-items-center">

        <div id="logo" className={styles.logo}>
          <a href="/" className="text-white">
          <Logo variant="mono" /></a>
        </div>

        <nav id="navbar" className={`${styles.topNav} ${styles.nav} navbar ${mobileNavBar ? styles.navbarMobile : ""}`} aria-label={t('nav.label')}>
          <ul className={styles.topNav}>
            {/* First in the DOM so it tops the mobile menu; CSS order puts it before theme and log-in on desktop (I-01.04). */}
            <li className={styles.langItem}><LanguageSelector /></li>
            {inRouter && openCanvas && profile ? (
              <AppNavItems onNavigate={() => setMobileNavBar(false)} />
            ) : (
              <>
                {navItem("main", t('nav.home'))}
                {navItem("about", t('nav.about'))}
                {navItem("contact", t('nav.contact'))}
              </>
            )}
            <li className={styles.themeItem}><ThemeSwitcher /></li>

            {!profile && !initializing && (
              <>
                <li className={styles.authItem}><span className={`lnk ${mobileNavBar ? "nav-link" : `btn ${styles.btnTop} ms-2`}`} {...clickable(() => handleMenuClick(() => setOpenLogin(true)))}>{tAuth('login.open')}</span></li>
                <li className={styles.authItem}><span className={`lnk ${mobileNavBar ? "nav-link" : `btn ${styles.btnTop} ms-1`}`} {...clickable(() => handleMenuClick(() => setOpenSignup(true)))}>{tAuth('signup.open')}</span></li>
              </>
            )}

            {profile && <li className={styles.authItem}><ProfileBar setOpenCanvas={setOpenCanvas} handleMenuClick={handleMenuClick} setOpenSettings={setOpenSettings} /></li>}
          </ul>
          {/* Dialogs live outside the list: a <ul> may only contain <li> (I-04.21). */}
          {!profile && openLogin && <Login setOpenLogin={handleSetOpenLogin} login={login} />}
          {!profile && openSignup && <Signup setOpenSignup={handleSetOpenSignup} signup={signup} />}

          <Icon
            name={mobileNavBar ? "close" : "menu"}
            className={styles.mobileNavToggle}
            aria-expanded={mobileNavBar}
            {...clickable(() => setMobileNavBar((prev) => !prev), mobileNavBar ? t('nav.menu_close') : t('nav.menu_open'))}
          />

          {profile && (
            <OverlayTrigger
              placement="bottom"
              trigger="click"
              rootClose
              overlay={<NotificationsPopover notifications={notifications} onCheckIn={handleCheckIn} onPause={handlePauseNotification} onStop={handleStopNotification} />}
            >
              <button
                type="button"
                className={`btn btn-link p-0 mx-2 ${styles.notificationsIcon} position-relative ${mobileNavBar ? "d-none" : "d-inline"}`}
                aria-label={notifications.length ? t('notifications.bell_count', { count: notifications.length }) : t('notifications.bell')}
              >
                <Icon name="bell" />

                {notifications.length > 0 && (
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
    </header>
  );
});

export default Header;
