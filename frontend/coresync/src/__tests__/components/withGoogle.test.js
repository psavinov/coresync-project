import { render, screen } from '@testing-library/react';
import WithGoogle, { GSI_STYLE_ID, googleClientId, reserveGsiStyleSlot } from '../../components/common/WithGoogle';
import Signup from '../../components/Signup';
import { useAuth } from '../../context/AuthContext';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
beforeEach(() => useAuth.mockReturnValue({ profile: null, signup: vi.fn() }));
afterEach(() => vi.unstubAllEnvs());

describe('Google only with a configured client id (B-004)', () => {
  test('WithGoogle renders its children only when a client id exists', () => {
    expect(googleClientId()).toBe('google-client-id');                 // vite.config test env
    const { unmount } = render(<WithGoogle><p>google stuff</p></WithGoogle>);
    expect(screen.getByText('google stuff')).toBeInTheDocument();
    unmount();
    vi.stubEnv('REACT_APP_GOOGLE_CLIENT_ID', '');
    render(<WithGoogle><p>google stuff</p></WithGoogle>);
    expect(screen.queryByText('google stuff')).toBeNull();
  });

  test('sign-up without a client id shows only the email form', () => {
    vi.stubEnv('REACT_APP_GOOGLE_CLIENT_ID', '');
    render(<Signup setOpenSignup={vi.fn()} signup={vi.fn()} />, FEEDBACK);
    expect(screen.queryByTestId('google-login')).toBeNull();
    expect(screen.queryByText('or sign up with email')).toBeNull();
    expect(screen.getByLabelText('Email')).toBeInTheDocument();
  });
});

describe("Google's inline button styles are never attempted under the CSP (B-032)", () => {
  // Google's client script: `if (head && css && !document.getElementById(styleId)) { …createElement('style')… }`.
  const gsiInjectsStyle = () => !document.getElementById(GSI_STYLE_ID);

  beforeEach(() => document.getElementById(GSI_STYLE_ID)?.remove());

  test('WithGoogle reserves the id with an inert, non-style element before the script loads', () => {
    expect(gsiInjectsStyle()).toBe(true);
    render(<WithGoogle><p>google stuff</p></WithGoogle>);
    const slot = document.getElementById(GSI_STYLE_ID);
    expect(slot.tagName).toBe('META');
    expect(slot.parentNode).toBe(document.head);
    expect(gsiInjectsStyle()).toBe(false);
  });

  test('reserving is idempotent and keeps an existing element', () => {
    reserveGsiStyleSlot();
    reserveGsiStyleSlot();
    expect(document.querySelectorAll(`#${GSI_STYLE_ID}`)).toHaveLength(1);
  });

  test('no slot without a client id (Google is never loaded)', () => {
    vi.stubEnv('REACT_APP_GOOGLE_CLIENT_ID', '');
    render(<WithGoogle><p>google stuff</p></WithGoogle>);
    expect(document.getElementById(GSI_STYLE_ID)).toBeNull();
  });
});
