import { render, screen } from '@testing-library/react';
import WithGoogle, { googleClientId } from '../../components/common/WithGoogle';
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
