import { act, render, screen, waitFor, within } from '@testing-library/react';
import { setCookieConsent } from '../../privacy/cookieConsent';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Header from '../../components/Header';
import { INBOX_POPPER_CONFIG } from '../../components/InboxPopover';
import Main from '../../components/Main';
import About from '../../components/About';
import Contact from '../../components/Contact';
import ProfileBar from '../../components/ProfileBar';
import Settings from '../../components/Settings';
import { ScrollProvider } from '../../context/ScrollContext';
import { useAuth } from '../../context/AuthContext';
import * as inboxApi from '../../util/api/inbox.api';
import { PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/inbox.api');

let auth;
beforeEach(() => {
  auth = { profile: null, login: vi.fn(), signup: vi.fn(), logout: vi.fn(), loginWithGoogle: vi.fn(), setProfile: vi.fn(), updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
});

const withRouter = ({ children }) => <MemoryRouter>{children}</MemoryRouter>;
const withScroll = (ui) => render(<ScrollProvider>{ui}</ScrollProvider>, FEEDBACK);

describe('static sections', () => {
  test('About renders its copy', () => {
    render(<About />);
    expect(screen.getByRole('heading', { name: 'Live by what matters most' })).toBeInTheDocument();
  });

  test('[B-121] About invites to the Help center, in the router and standalone', () => {
    const { unmount } = render(<MemoryRouter><About /></MemoryRouter>);
    expect(screen.getByText(/Want the details\? Our Help center explains/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Explore the Help center' })).toHaveAttribute('href', '/help');
    unmount();
    render(<About />);
    expect(screen.getByRole('link', { name: 'Explore the Help center' })).toHaveAttribute('href', '/help');
  });

  test('Contact renders contact info and map', () => {
    setCookieConsent({ media: true });   // SF-038: the Google Maps frame needs consent to external media
    render(<Contact />);
    expect(screen.getByText('info@coresync.me')).toBeInTheDocument();
    expect(screen.getByTitle('CoreSync location')).toBeInTheDocument();
  });

  test('[FE-16] social icons are decorative until a profile URL is configured', () => {
    setCookieConsent({ media: true });   // map loaded: no consent placeholder (its button and link)
    render(<Contact />);
    // DS-17: the email address is a mailto link; no social links (I-14.17: plus the one-pager and partnership links)
    const links = screen.queryAllByRole('link');
    expect(links.map((a) => a.getAttribute('href'))).toEqual(['/docs/coresync-one-pager.pdf', 'mailto:partnership@coresync.me', 'mailto:info@coresync.me']);
    expect(screen.queryAllByRole('button')).toHaveLength(0);
  });

  test('[I-14.17] Investors and Integrations cards under the intro, before the map', async () => {
    render(<Contact />);
    const investors = screen.getByRole('heading', { level: 3, name: 'Investors' }).parentElement;
    const integrations = screen.getByRole('heading', { level: 3, name: 'Integrations' }).parentElement;
    expect(investors.parentElement).toBe(integrations.parentElement);   // one row
    expect(investors).toHaveTextContent("We're looking for investors, does it sound interesting to you? Take a look at our one-pager!");
    const onePager = within(investors).getByRole('link', { name: 'one-pager' });
    expect(onePager).toHaveAttribute('href', '/docs/coresync-one-pager.pdf');
    expect(onePager).toHaveAttribute('target', '_blank');
    expect(onePager).toHaveAttribute('rel', 'noopener noreferrer');
    expect(onePager).toHaveAccessibleDescription('(PDF, opens in a new tab)');
    expect(within(investors).getByText('(PDF, opens in a new tab)')).toHaveClass('visually-hidden');
    expect(within(integrations).getByRole('link', { name: 'reach out' })).toHaveAttribute('href', 'mailto:partnership@coresync.me');
    const intro = screen.getByText('Questions, ideas or feedback? Get in touch!');
    const mapPlaceholder = screen.getByText(/The map is provided by Google Maps/);
    expect(intro.compareDocumentPosition(investors) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(integrations.compareDocumentPosition(mapPlaceholder) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(await axeViolations(screen.getByRole('heading', { name: 'Contact' }).closest('section'))).toEqual([]);
  });

  test('Contact says where we are based, between the invitation cards and the map, which sits in a margin', () => {
    render(<Contact />);
    const integrations = screen.getByRole('heading', { level: 3, name: 'Integrations' }).parentElement;
    const location = screen.getByText(/currently based in 🇪🇸 Madrid, but not limited to it/);
    expect(location).toHaveTextContent('around the globe');
    const mapPlaceholder = screen.getByText(/The map is provided by Google Maps/);
    expect(integrations.compareDocumentPosition(location) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(location.compareDocumentPosition(mapPlaceholder) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(mapPlaceholder.closest('section > div:not(.container)')).not.toBeNull();   // the margin wrapper, outside the containers
  });

  test('[I-14.17] the served one-pager is the latest one in docs/', async () => {
    const { createHash } = await import('node:crypto');
    const { existsSync, readFileSync } = await import('node:fs');
    const { latestOnePager, TARGET } = await import('../../../scripts/sync-one-pager.mjs');
    expect(existsSync(TARGET)).toBe(true);
    const source = latestOnePager();
    if (!source) return;   // docs/ isn't there (e.g. inside the image build): nothing to compare
    const sha = (path) => createHash('sha256').update(readFileSync(path)).digest('hex');
    expect(sha(TARGET), 'run `npm run sync:one-pager`').toBe(sha(source));
  });

  test('[FE-16] configured social profiles render as labelled links', async () => {
    vi.stubEnv('REACT_APP_SOCIAL_LINKEDIN', 'https://linkedin.example/coresync');
    vi.resetModules();
    const { default: IsolatedContact } = await import('../../components/Contact');
    vi.unstubAllEnvs();
    render(<IsolatedContact />);
    const link = screen.getByRole('link', { name: 'CoreSync on LinkedIn' });
    expect(link).toHaveAttribute('href', 'https://linkedin.example/coresync');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  });
});

describe('Main', () => {
  test('anonymous visitor gets "Get started", which opens signup', () => {
    render(<Main setOpenCanvas={vi.fn()} />);
    userEvent.click(screen.getByText('Get started'));
    expect(screen.getByText('Create your account')).toBeInTheDocument();
  });

  test('signup modal can switch to login', () => {
    render(<Main setOpenCanvas={vi.fn()} />);
    userEvent.click(screen.getByText('Get started'));
    userEvent.click(within(screen.getByRole('dialog')).getByText('Log in'));   // DS-17: the hero has its own Log in
    expect(screen.getByText('Log in to CoreSync')).toBeInTheDocument();
  });

  test('logged-in user gets "Keep improving", which opens the canvas', () => {
    auth.profile = PROFILE;
    const setOpenCanvas = vi.fn();
    render(<Main setOpenCanvas={setOpenCanvas} />);
    userEvent.click(screen.getByText('Keep improving'));
    expect(setOpenCanvas).toHaveBeenCalledWith(true);
  });
});

describe('ProfileBar', () => {
  const renderBar = () => {
    const props = { setOpenCanvas: vi.fn(), setOpenSettings: vi.fn(), handleMenuClick: vi.fn((fn) => fn()) };
    auth.profile = PROFILE;
    render(<ProfileBar {...props} />, { wrapper: withRouter });
    userEvent.click(screen.getByText(PROFILE.name));
    return props;
  };

  test('opens the canvas', () => {
    const props = renderBar();
    userEvent.click(screen.getByText('My CoreSync'));
    expect(props.setOpenCanvas).toHaveBeenCalledWith(true);
  });

  test('opens settings', () => {
    const props = renderBar();
    userEvent.click(screen.getByText('Settings'));
    expect(props.setOpenSettings).toHaveBeenCalledWith(true);
  });

  test('logs out and closes the canvas', () => {
    auth.logout.mockImplementation((cb) => cb());
    const props = renderBar();
    userEvent.click(screen.getByText('Log out'));
    expect(auth.logout).toHaveBeenCalled();
    expect(props.setOpenCanvas).toHaveBeenCalledWith(false);
  });
});

test('ProfileBar: logout everywhere', () => {
  const props = { setOpenCanvas: vi.fn(), setOpenSettings: vi.fn(), handleMenuClick: vi.fn((fn) => fn()) };
  auth.profile = PROFILE;
  auth.logout.mockImplementation((cb) => cb());
  render(<ProfileBar {...props} />, { wrapper: withRouter });
  userEvent.click(screen.getByText(PROFILE.name));
  userEvent.click(screen.getByText('Log out on all devices'));
  expect(auth.logout).toHaveBeenCalledWith(expect.any(Function), { everywhere: true });
  expect(props.setOpenCanvas).toHaveBeenCalledWith(false);
});

test('Header hides Login / Sign Up while the session is being restored', () => {
  auth.initializing = true;
  withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
  expect(screen.queryByText('Login')).toBeNull();
  expect(screen.queryByText('Sign up')).toBeNull();
});

describe('Header', () => {
  test('anonymous: shows Login / Sign Up and opens the modals', () => {
    withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    userEvent.click(screen.getByText('Log in'));
    expect(screen.getByText('Log in to CoreSync')).toBeInTheDocument();
    userEvent.click(screen.getByText('Sign up', { selector: '.btn-link' }));
    expect(screen.getByText('Create your account')).toBeInTheDocument();
  });

  test('logging out closes the canvas; a first render without a profile does not (session may be restoring)', () => {
    const setOpenCanvas = vi.fn();
    auth.profile = PROFILE;
    const { rerender } = withScroll(<Header setOpenCanvas={setOpenCanvas} openCanvas />);
    expect(setOpenCanvas).not.toHaveBeenCalled();
    auth = { ...auth, profile: null };
    rerender(<ScrollProvider><Header setOpenCanvas={setOpenCanvas} openCanvas sectionToOpen="main" /></ScrollProvider>);   // new prop: Header is memo()ed
    expect(setOpenCanvas).toHaveBeenCalledWith(false);
  });

  test('anonymous first render leaves the route alone', () => {
    const setOpenCanvas = vi.fn();
    withScroll(<Header setOpenCanvas={setOpenCanvas} openCanvas />);
    expect(setOpenCanvas).not.toHaveBeenCalled();
  });

  test('nav links scroll to sections and close the canvas', () => {
    const setOpenCanvas = vi.fn();
    auth.profile = PROFILE;
    inboxApi.getUnreadCountAPICall.mockImplementation(() => {});
    withScroll(<Header setOpenCanvas={setOpenCanvas} openCanvas />);
    userEvent.click(screen.getByText('About'));
    expect(setOpenCanvas).toHaveBeenCalledWith(false);
  });

  test('[B-108] one item order for desktop and the mobile sheet: page links, language, theme, log-in / profile', () => {
    const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    const order = () => [...container.querySelectorAll('#navbar > ul > li')]
      .map((li) => li.className.match(/(lang|theme|auth)-item/)?.[1] || 'link');
    const expected = ['link', 'link', 'link', 'link', 'lang', 'theme', 'auth', 'auth'];
    expect(order()).toEqual(expected);
    userEvent.click(container.querySelector('.menu-toggle'));
    expect(order()).toEqual(expected);
  });

  test('[B-119] widening the window to desktop while the menu sheet is open closes it', () => {
    const original = window.matchMedia;
    const listeners = new Set();
    const query = { matches: false, addEventListener: (_, fn) => listeners.add(fn), removeEventListener: (_, fn) => listeners.delete(fn) };
    window.matchMedia = vi.fn(() => query);
    try {
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.menu-toggle'));
      expect(container.querySelector('#navbar')).toHaveClass('nav-open');
      expect(window.matchMedia).toHaveBeenCalledWith('(min-width: 992px)');
      query.matches = true;
      act(() => listeners.forEach((fn) => fn()));
      expect(container.querySelector('#navbar')).not.toHaveClass('nav-open');
      expect(container.querySelector('.menu-toggle')).toHaveAttribute('aria-expanded', 'false');
      expect(listeners.size).toBe(0);                 // stops listening once closed
    } finally {
      window.matchMedia = original;
    }
  });

  test('mobile toggle switches the nav mode', () => {
    const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    userEvent.click(container.querySelector('.menu-toggle'));
    expect(container.querySelector('#navbar')).toHaveClass('nav-open');
  });

  test('DI-006: Log in from the phone menu closes the menu', () => {
    inboxApi.getUnreadCountAPICall.mockImplementation(() => {});
    const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    const toggle = container.querySelector('.menu-toggle');
    userEvent.click(toggle);
    userEvent.click(screen.getByText('Log in'));
    expect(container.querySelector('#navbar')).not.toHaveClass('nav-open');
  });

  test('DI-006: a menu left open is closed when the login lands', () => {
    inboxApi.getUnreadCountAPICall.mockImplementation(() => {});
    const { container, rerender } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    userEvent.click(container.querySelector('.menu-toggle'));
    expect(container.querySelector('#navbar')).toHaveClass('nav-open');
    auth = { ...auth, profile: PROFILE };
    rerender(<ScrollProvider><Header setOpenCanvas={vi.fn()} openCanvas /></ScrollProvider>);
    expect(container.querySelector('#navbar')).not.toHaveClass('nav-open');
  });

  describe('logged in', () => {
    const NOW = new Date();
    const ITEMS = [
      { id: '01B', type: 'reminder.due', i18n: { code: 'REMINDER_DUE', params: { summary: 'Call mom' } }, data: {},
        priority: 'high', created_at: new Date(NOW.getTime() - 5 * 60 * 1000).toISOString(), read_at: null },
      { id: '01A', type: 'report.ready', i18n: { code: 'REPORT_READY', params: {} }, data: { report_id: 'r1' },
        priority: 'normal', created_at: new Date(NOW.getTime() - 3 * 86400 * 1000).toISOString(), read_at: '2026-01-01T00:00:00' },
    ];

    beforeEach(() => {
      auth.profile = PROFILE;
      inboxApi.getUnreadCountAPICall.mockImplementation((u, t, ok) => ok({ unread: 1 }));
      inboxApi.getInboxAPICall.mockImplementation((u, t, opts, ok) => ok({ items: ITEMS, next_before: null }));
    });

    test('the badge shows the unread count (I-08.15)', () => {
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      expect(inboxApi.getUnreadCountAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(container.querySelector('.notification-count')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Notifications (1)' })).toBeInTheDocument();
      expect(screen.getByText(PROFILE.name)).toBeInTheDocument();
    });

    test('opening the bell lists notifications grouped Today / Earlier with texts from their codes', async () => {
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      const today = await screen.findByRole('region', { name: 'Today' });
      expect(today).toHaveTextContent('Reminder: Call mom');
      expect(today).toHaveTextContent('5 minutes ago');
      expect(screen.getByRole('region', { name: 'Earlier' })).toHaveTextContent('Your weekly report is ready');
      expect(screen.getByRole('link', { name: /Your weekly report is ready/ })).toHaveAttribute('href', '/app/report/r1');   // RP-01
      expect(screen.getByRole('link', { name: /Reminder: Call mom/ })).toHaveAttribute('href', '/app');
    });

    test('opening an unread item marks it read and updates the badge', async () => {
      inboxApi.markReadAPICall.mockImplementation((u, id, t, ok) => ok({ unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      userEvent.click(await screen.findByRole('link', { name: /Reminder: Call mom/ }));
      expect(inboxApi.markReadAPICall).toHaveBeenCalledWith('u1', '01B', 'jwt-token', expect.any(Function), expect.any(Function));
      await waitFor(() => expect(screen.getByRole('button', { name: 'Notifications' })).toBeInTheDocument());
    });

    test('Mark all read', async () => {
      inboxApi.markAllReadAPICall.mockImplementation((u, t, ok) => ok({ marked: 1, unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      userEvent.click(await screen.findByRole('button', { name: 'Mark all read' }));
      expect(inboxApi.markAllReadAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
      await waitFor(() => expect(screen.getByRole('button', { name: 'Notifications' })).toBeInTheDocument());
    });

    test('[B-110] Clear read removes the read ones and offers Undo, which restores them; the inbox stays open', async () => {
      inboxApi.clearReadAPICall.mockImplementation((u, t, ok) => ok({ cleared: 1, batch: '01BATCH', unread: 1 }));
      inboxApi.restoreNotificationsAPICall.mockImplementation((u, b, t, ok) => ok({ restored: 1, unread: 1 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      userEvent.click(await screen.findByRole('button', { name: 'Clear read' }));
      expect(inboxApi.clearReadAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(screen.queryByText('Your weekly report is ready')).toBeNull();
      expect(screen.getByRole('status')).toHaveTextContent('1 notification cleared.');
      const undo = screen.getByRole('button', { name: 'Undo' });
      expect(undo).toHaveFocus();
      expect(screen.getByRole('dialog', { name: 'Notifications' })).toBeInTheDocument();
      userEvent.click(undo);
      expect(inboxApi.restoreNotificationsAPICall).toHaveBeenCalledWith('u1', '01BATCH', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(await screen.findByText('Your weekly report is ready')).toBeInTheDocument();
    });

    test('[B-110] each notification has a dismiss button; dismissing an unread one updates the badge', async () => {
      inboxApi.clearNotificationAPICall.mockImplementation((u, id, t, ok) => ok({ batch: '01BATCH', unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      userEvent.click(await screen.findByRole('button', { name: 'Dismiss: Reminder: Call mom' }));
      expect(inboxApi.clearNotificationAPICall).toHaveBeenCalledWith('u1', '01B', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(screen.queryByText('Reminder: Call mom')).toBeNull();
      expect(screen.getByRole('status')).toHaveTextContent('Notification dismissed.');
      expect(screen.getByRole('button', { name: 'Notifications' })).toBeInTheDocument();
      expect(await axeViolations(screen.getByRole('dialog', { name: 'Notifications' }))).toEqual([]);
    });

    test('[B-110] Clear all removes every notification in one go, zeroes the badge and can be undone', async () => {
      inboxApi.clearAllAPICall.mockImplementation((u, t, ok) => ok({ cleared: 2, batch: '01BATCH', unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      userEvent.click(await screen.findByRole('button', { name: 'Clear all' }));
      expect(inboxApi.clearAllAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(within(screen.getByRole('dialog', { name: 'Notifications' })).queryByRole('listitem')).toBeNull();
      expect(screen.getByRole('status')).toHaveTextContent('2 notifications cleared.');
      expect(screen.getByRole('button', { name: 'Undo' })).toHaveFocus();
      expect(screen.getByRole('button', { name: 'Notifications' })).toBeInTheDocument();
    });

    test('[B-110] with everything read only "Clear all" is offered (Clear read would do the same)', async () => {
      inboxApi.getInboxAPICall.mockImplementation((u, t, opts, ok) => ok({ items: [ITEMS[1]] }));
      inboxApi.getUnreadCountAPICall.mockImplementation((u, t, ok) => ok({ unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications' }));
      expect(await screen.findByRole('button', { name: 'Clear all' })).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Clear read' })).toBeNull();
    });

    test('[B-111] the inbox keeps its own class (Overlay passes one too), so its size rules apply on the first open', async () => {
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      const inbox = await screen.findByRole('dialog', { name: 'Notifications' });
      expect(inbox).toHaveClass('popover-notifications', 'popover');
    });

    test('[B-111] below lg the inbox is a sheet fixed under the bell, 8 px from both edges; Popper places it above', () => {
      const [sheet] = INBOX_POPPER_CONFIG.modifiers;
      const original = window.matchMedia;
      const run = (mobile) => {
        window.matchMedia = vi.fn(() => ({ matches: mobile }));
        const state = { elements: { reference: { getBoundingClientRect: () => ({ bottom: 67.4 }) } },
          styles: { popper: { position: 'absolute', transform: 'translate(87px, 75px)' }, arrow: { left: '10px' } } };
        sheet.fn({ state });
        return state.styles;
      };
      const mobile = run(true);
      expect(mobile.popper).toMatchObject({ position: 'fixed', top: '75px', left: '8px', right: '8px', transform: 'none', maxWidth: 'none' });
      expect(mobile.popper.maxHeight).toMatch(/^calc\(100dvh - 75px/);
      expect(mobile.arrow).toEqual({ display: 'none' });
      expect(run(false).popper).toEqual({ position: 'absolute', transform: 'translate(87px, 75px)' });
      expect(sheet).toMatchObject({ phase: 'beforeWrite', requires: ['computeStyles'] });
      window.matchMedia = original;
    });

    test('[B-110] no "Clear read" while nothing is read', async () => {
      inboxApi.getInboxAPICall.mockImplementation((u, t, opts, ok) => ok({ items: [ITEMS[0]] }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications (1)' }));
      await screen.findByText('Reminder: Call mom');
      expect(screen.queryByRole('button', { name: 'Clear read' })).toBeNull();
    });

    test('the inbox is a dialog named "Notifications", not a tooltip (B-014)', async () => {
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      const bell = screen.getByRole('button', { name: 'Notifications (1)' });
      expect(bell).toHaveAttribute('aria-haspopup', 'dialog');
      userEvent.click(bell);
      const inbox = await screen.findByRole('dialog', { name: 'Notifications' });
      expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
      const heading = screen.getByRole('heading', { level: 2, name: 'Notifications' });
      expect(heading).not.toContainElement(screen.getByRole('button', { name: 'Mark all read' }));
      expect(await axeViolations(inbox)).toEqual([]);
    });

    test('empty state', async () => {
      inboxApi.getInboxAPICall.mockImplementation((u, t, opts, ok) => ok({ items: [] }));
      inboxApi.getUnreadCountAPICall.mockImplementation((u, t, ok) => ok({ unread: 0 }));
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByRole('button', { name: 'Notifications' }));
      expect(await screen.findByText("You're all caught up.")).toBeInTheDocument();
    });

    test('opens settings from the profile menu', () => {
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByText(PROFILE.name));
      userEvent.click(screen.getByText('Settings'));
      expect(screen.getByText('This name appears in your reports.')).toBeInTheDocument();
    });
  });
});

describe('Settings', () => {
  const renderSettings = (profile = PROFILE) => {
    auth.profile = profile;
    const setOpenSettings = vi.fn();
    render(<Settings setOpenSettings={setOpenSettings} />);
    return setOpenSettings;
  };

  test('renders the current profile', () => {
    renderSettings();
    expect(screen.getByLabelText('Name')).toHaveValue('Ada Lovelace');
    expect(screen.getByLabelText('Date of birth')).toHaveValue('1990-01-02');
    userEvent.click(screen.getByRole('tab', { name: 'Account' }));   // I-05.16: email lives in Account
    expect(screen.getByLabelText('Email')).toHaveValue('ada@example.com');
  });

  test('saves edits and keeps the token', () => {
    auth.updateProfile.mockImplementation((id, token, update, ok) => ok({ ...update, token: undefined }));
    renderSettings({ ...PROFILE, date_of_birth: null });
    userEvent.clear(screen.getByLabelText('Name'));
    userEvent.type(screen.getByLabelText('Name'), 'Ada K.');
    userEvent.click(screen.getByRole('tab', { name: 'Account' }));
    userEvent.click(screen.getByLabelText('Send me CoreSync news'));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(auth.updateProfile).toHaveBeenCalledWith('u1', 'jwt-token', expect.objectContaining({
      name: 'Ada K.', subscribed_to_news: true,
    }), expect.any(Function), expect.any(Function));
    expect(screen.getByText('Profile updated.')).toBeInTheDocument();
  });

  test('shows a fallback error', () => {
    auth.updateProfile.mockImplementation((id, token, update, ok, err) => err({}));
    renderSettings();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText("We couldn't update your profile. Please try again later.")).toBeInTheDocument();
  });

  test('closes', () => {
    const setOpenSettings = renderSettings();
    userEvent.click(screen.getByText('Close'));
    expect(setOpenSettings).toHaveBeenCalledWith(false);
  });

  test('[FE-11] only editable fields are sent (no token/_id/source)', () => {
    renderSettings();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const payload = auth.updateProfile.mock.calls[0][2];
    expect(payload).not.toHaveProperty('token');
    expect(payload).not.toHaveProperty('_id');
  });

  test('[FE-11] empty date of birth is not displayed as today', () => {
    renderSettings({ ...PROFILE, date_of_birth: null });
    expect(screen.getByLabelText('Date of birth')).toHaveValue('');
  });

  test('[FE-07] shows the server error message', () => {
    auth.updateProfile.mockImplementation((id, token, update, ok, err) => err({ message: 'Email already taken' }));
    renderSettings();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText('Email already taken')).toBeInTheDocument();
  });
});
