import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Header from '../../components/Header';
import Main from '../../components/Main';
import About from '../../components/About';
import Contact from '../../components/Contact';
import ProfileBar from '../../components/ProfileBar';
import Settings from '../../components/Settings';
import { ScrollProvider } from '../../context/ScrollContext';
import { useAuth } from '../../context/AuthContext';
import * as notificationApi from '../../util/api/notification.api';
import { PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import * as actionLogApi from '../../util/api/actionLog.api';
import { formatIsoDay } from '../../util/dates';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/notification.api');
vi.mock('../../util/api/actionLog.api');

let auth;
beforeEach(() => {
  auth = { profile: null, login: vi.fn(), signup: vi.fn(), logout: vi.fn(), loginWithGoogle: vi.fn(), setProfile: vi.fn(), updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
});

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
    render(<ProfileBar {...props} />);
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
  render(<ProfileBar {...props} />);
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
    notificationApi.getNotificationsAPICall.mockImplementation(() => {});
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
    const NOTIFS = [{ _id: 'a1', summary: 'Call mom' }, { _id: 'a2', summary: 'Gym' }];

    beforeEach(() => {
      auth.profile = PROFILE;
      notificationApi.getNotificationsAPICall.mockImplementation((u, t, ok) => ok(NOTIFS));
    });

    test('Done checks the occurrence of today in, removes the item and offers Undo (I-02.03)', async () => {
      actionLogApi.checkInAPICall.mockImplementation((u, a, d, s, t, ok) => ok({}));
      actionLogApi.undoCheckInAPICall.mockImplementation((u, a, d, t, ok) => ok({}));
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      userEvent.click(await screen.findByRole('button', { name: 'Mark "Call mom" as done' }));
      expect(actionLogApi.checkInAPICall).toHaveBeenCalledWith('u1', 'a1', formatIsoDay(new Date()), 'done', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(screen.queryByText('Call mom', { selector: 'td' })).toBeNull();
      expect(screen.getByText('Nice! "Call mom" is done.')).toBeInTheDocument();
      const loads = notificationApi.getNotificationsAPICall.mock.calls.length;
      userEvent.click(screen.getByRole('button', { name: 'Undo' }));
      expect(actionLogApi.undoCheckInAPICall).toHaveBeenCalledWith('u1', 'a1', formatIsoDay(new Date()), 'jwt-token', expect.any(Function), expect.any(Function));
      expect(notificationApi.getNotificationsAPICall.mock.calls.length).toBe(loads + 1);   // the item is due again
    });

    test('Skip records a skipped check-in; a failed save puts the item back with an error', async () => {
      actionLogApi.checkInAPICall.mockImplementation((u, a, d, s, t, ok, err) => err({ message: 'Offline' }));
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      userEvent.click(await screen.findByRole('button', { name: 'Skip "Gym" today' }));
      expect(actionLogApi.checkInAPICall.mock.calls[0][3]).toBe('skipped');
      expect(await screen.findByText('Gym', { selector: 'td' })).toBeInTheDocument();
      expect(screen.getByText('Offline')).toBeInTheDocument();
    });

    test('loads notifications for the user and shows the badge', () => {
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
      expect(container.querySelector('.notification-count')).toBeInTheDocument();
      expect(screen.getByText(PROFILE.name)).toBeInTheDocument();
    });

    test('lists notifications and pauses one', async () => {
      notificationApi.setNotificationModeAPICall.mockImplementation((u, a, mode, t, ok) => ok({}));
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      expect(await screen.findByText('Call mom')).toBeInTheDocument();
      userEvent.click(document.querySelectorAll('.cs-icon-pause')[0]);
      expect(notificationApi.setNotificationModeAPICall).toHaveBeenCalledWith('u1', 'a1', 1, 'jwt-token', expect.any(Function), expect.any(Function));
      await waitFor(() => expect(screen.queryByText('Call mom')).not.toBeInTheDocument());
    });

    test('stops a notification after confirmation', async () => {
      notificationApi.setNotificationModeAPICall.mockImplementation((u, a, mode, t, ok) => ok({}));
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      await screen.findByText('Gym');
      userEvent.click(document.querySelectorAll('.cs-icon-bell-off')[1]);
      expect(await screen.findByText(/reminders for "Gym"/)).toBeInTheDocument();
      userEvent.click(screen.getByRole('button', { name: 'Stop reminders' }));
      await waitFor(() => expect(notificationApi.setNotificationModeAPICall).toHaveBeenCalledWith('u1', 'a2', 2, 'jwt-token', expect.any(Function), expect.any(Function)));
    });

    test('does not stop a notification when not confirmed', async () => {
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      await screen.findByText('Gym');
      userEvent.click(document.querySelectorAll('.cs-icon-bell-off')[1]);
      userEvent.click(await screen.findByRole('button', { name: 'Cancel' }));
      await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Stop these notifications?' })).toBeNull());
      expect(notificationApi.setNotificationModeAPICall).not.toHaveBeenCalled();
    });

    test('empty state', async () => {
      notificationApi.getNotificationsAPICall.mockImplementation((u, t, ok) => ok([]));
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      expect(await screen.findByText('No actions for today')).toBeInTheDocument();
    });

    test('opens settings from the profile menu', () => {
      withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(screen.getByText(PROFILE.name));
      userEvent.click(screen.getByText('Settings'));
      expect(screen.getByText('This name appears in your reports.')).toBeInTheDocument();
    });

    test('[FE-09] notification table renders valid DOM (<tr> needs <tbody>)', async () => {
      const { container } = withScroll(<Header setOpenCanvas={vi.fn()} openCanvas={false} />);
      userEvent.click(container.querySelector('.cs-icon-bell'));
      await screen.findByText('Call mom');
      expect(document.querySelector('.notification-item').parentElement.tagName).toBe('TBODY');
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
    expect(screen.getByLabelText('Email')).toHaveValue('ada@example.com');
    expect(screen.getByLabelText('Date of birth')).toHaveValue('1990-01-02');
  });

  test('saves edits and keeps the token', () => {
    auth.updateProfile.mockImplementation((id, token, update, ok) => ok({ ...update, token: undefined }));
    renderSettings();
    userEvent.clear(screen.getByLabelText('Name'));
    userEvent.type(screen.getByLabelText('Name'), 'Ada K.');
    userEvent.click(screen.getByLabelText('Send me CoreSync news'));
    userEvent.click(screen.getByText('Social'));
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
    userEvent.click(screen.getByText('Social'));
    await act(async () => { userEvent.click(document.querySelector('.cs-icon-location').closest('button')); });
    expect(await screen.findByDisplayValue('Madrid, Spain')).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toContain('lat=40.4&lon=-3.7');
  });

  test('"Locate me" reports geolocation errors', () => {
    navigator.geolocation = { getCurrentPosition: (ok, err) => err({ message: 'User denied Geolocation' }) };
    renderSettings();
    userEvent.click(screen.getByText('Social'));
    userEvent.click(document.querySelector('.cs-icon-location').closest('button'));
    expect(screen.getByText('User denied Geolocation')).toBeInTheDocument();
  });

  test('"Locate me" without geolocation support', () => {
    const original = navigator.geolocation;
    delete navigator.geolocation;
    renderSettings();
    userEvent.click(screen.getByText('Social'));
    userEvent.click(document.querySelector('.cs-icon-location').closest('button'));
    expect(screen.getByText("Your browser can't share your location.")).toBeInTheDocument();
    navigator.geolocation = original;
  });

  test('[FE-11] reverse geocoding falls back to town/village when there is no city', async () => {
    navigator.geolocation = { getCurrentPosition: (ok) => ok({ coords: { latitude: 1, longitude: 2 } }) };
    fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ address: { town: 'Sitges', country: 'Spain' } }) });
    renderSettings();
    userEvent.click(screen.getByText('Social'));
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
