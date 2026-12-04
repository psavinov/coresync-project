import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Header from '../../components/Header';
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
    expect(screen.getByRole('heading', { name: 'What it is all about' })).toBeInTheDocument();
  });

  test('Contact renders contact info and map', () => {
    render(<Contact />);
    expect(screen.getByText('info@coresync.me')).toBeInTheDocument();
    expect(screen.getByTitle('CoreSync location')).toBeInTheDocument();
  });

  test('[FE-16] social icons are decorative until a profile URL is configured', () => {
    render(<Contact />);
    expect(screen.queryAllByRole('link')).toHaveLength(0);
    expect(screen.queryAllByRole('button')).toHaveLength(0);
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
    userEvent.click(screen.getByText('Log in'));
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

  test('mobile toggle switches the nav mode', () => {
    const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
    userEvent.click(container.querySelector('.mobile-nav-toggle'));
    expect(container.querySelector('#navbar')).toHaveClass('navbar-mobile');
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
      expect(screen.getByRole('link', { name: /Your weekly report is ready/ })).toHaveAttribute('href', '/app/report');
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
    renderSettings({ ...PROFILE, date_of_birth: null });   // with a date of birth the age range is derived (B-008)
    userEvent.clear(screen.getByLabelText('Name'));
    userEvent.type(screen.getByLabelText('Name'), 'Ada K.');
    userEvent.click(screen.getByRole('tab', { name: 'Account' }));
    userEvent.click(screen.getByLabelText('Send me CoreSync news'));
    userEvent.click(screen.getByText('Social & privacy'));
    userEvent.selectOptions(screen.getByLabelText('Gender'), 'female');
    userEvent.selectOptions(screen.getByLabelText('Age range'), '25-34');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(auth.updateProfile).toHaveBeenCalledWith('u1', 'jwt-token', expect.objectContaining({
      name: 'Ada K.', subscribed_to_news: true, gender: 'female', age_range: '25-34',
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

  test('"Locate me" fills the location from reverse geocoding', async () => {
    navigator.geolocation = { getCurrentPosition: (ok) => ok({ coords: { latitude: 40.4, longitude: -3.7 } }) };
    fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ address: { city: 'Madrid', country: 'Spain' } }) });
    renderSettings();
    userEvent.click(screen.getByText('Social & privacy'));
    await act(async () => { userEvent.click(document.querySelector('.cs-icon-location').closest('button')); });
    expect(await screen.findByDisplayValue('Madrid, Spain')).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toContain('lat=40.4&lon=-3.7');
  });

  test('"Locate me" reports geolocation errors', () => {
    navigator.geolocation = { getCurrentPosition: (ok, err) => err({ message: 'User denied Geolocation' }) };
    renderSettings();
    userEvent.click(screen.getByText('Social & privacy'));
    userEvent.click(document.querySelector('.cs-icon-location').closest('button'));
    expect(screen.getByText('User denied Geolocation')).toBeInTheDocument();
  });

  test('"Locate me" without geolocation support', () => {
    const original = navigator.geolocation;
    delete navigator.geolocation;
    renderSettings();
    userEvent.click(screen.getByText('Social & privacy'));
    userEvent.click(document.querySelector('.cs-icon-location').closest('button'));
    expect(screen.getByText("Your browser can't share your location.")).toBeInTheDocument();
    navigator.geolocation = original;
  });

  test('[FE-11] reverse geocoding falls back to town/village when there is no city', async () => {
    navigator.geolocation = { getCurrentPosition: (ok) => ok({ coords: { latitude: 1, longitude: 2 } }) };
    fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ address: { town: 'Sitges', country: 'Spain' } }) });
    renderSettings();
    userEvent.click(screen.getByText('Social & privacy'));
    await act(async () => { userEvent.click(document.querySelector('.cs-icon-location').closest('button')); });
    expect(await screen.findByDisplayValue('Sitges, Spain', {}, { timeout: 200 })).toBeInTheDocument();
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
