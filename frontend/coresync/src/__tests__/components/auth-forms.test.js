import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Login from '../../components/Login';
import Signup, { googleIdentity } from '../../components/Signup';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';
import * as googleOAuth from '@react-oauth/google'; // mocked in setupTests.js
import { MIN_FILL_MS, botCheckReadyAt } from '../../components/common/BotCheck';
import { inviteFromLink, useInviteRequired } from '../../util/betaInvite';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/betaInvite', () => ({ useInviteRequired: vi.fn(() => false), inviteFromLink: vi.fn(() => '') }));

let auth;
beforeEach(() => {
  auth = { login: vi.fn(), loginWithGoogle: vi.fn(), setProfile: vi.fn(), profile: null };
  useAuth.mockReturnValue(auth);
});

describe('Login', () => {
  const renderLogin = () => {
    const setOpenLogin = vi.fn();
    render(<Login setOpenLogin={setOpenLogin} />);
    return setOpenLogin;
  };

  const fill = () => {
    userEvent.type(screen.getByPlaceholderText('Email'), 'ada@example.com');
    userEvent.type(screen.getByPlaceholderText('Password'), 'pw');
  };

  test('submits credentials and closes on success', () => {
    auth.login.mockImplementation((e, p, ok) => ok(PROFILE));
    const setOpenLogin = renderLogin();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(auth.login).toHaveBeenCalledWith('ada@example.com', 'pw', expect.any(Function), expect.any(Function),
      { remember: false });
    expect(setOpenLogin).toHaveBeenCalledWith(false);
  });

  test('[I-05.22] "Remember me" is off by default, explained, and sent with the login when ticked', () => {
    renderLogin();
    const box = screen.getByRole('checkbox', { name: 'Remember me' });
    expect(box).not.toBeChecked();
    expect(box).toHaveAccessibleDescription(/Leave it off on a shared computer/);
    userEvent.click(box);
    expect(box).toBeChecked();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(auth.login).toHaveBeenCalledWith('ada@example.com', 'pw', expect.any(Function), expect.any(Function),
      { remember: true });
  });

  test('[I-05.22] the login form with "Remember me" has no axe violations', async () => {
    renderLogin();
    expect(await axeViolations(document.body)).toEqual([]);
  });

  test('[I-05.22] the choice also goes with a Google login', () => {
    renderLogin();
    userEvent.click(screen.getByRole('checkbox', { name: 'Remember me' }));
    userEvent.click(screen.getByText('Google success'));
    expect(auth.loginWithGoogle).toHaveBeenCalledWith({ credential: 'google-credential' }, expect.any(Function),
      expect.any(Function), { remember: true });
  });

  test('Enter submits the form (once)', () => {
    renderLogin();
    fill();
    userEvent.type(screen.getByPlaceholderText('Password'), '{enter}');
    expect(auth.login).toHaveBeenCalledTimes(1);
  });

  test('empty credentials are rejected client-side', () => {
    renderLogin();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByText('Enter your email and password.')).toBeInTheDocument();
    expect(auth.login).not.toHaveBeenCalled();
  });

  test('Escape closes the dialog', () => {
    const setOpenLogin = renderLogin();
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' });
    expect(setOpenLogin).toHaveBeenCalledWith(false);
  });

  test('the dialog is labelled for assistive technology', () => {
    renderLogin();
    expect(screen.getByRole('dialog', { name: 'Log in to CoreSync' })).toHaveAttribute('aria-modal', 'true');
  });

  test('shows a spinner while logging in', () => {
    renderLogin();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByText('Logging in…')).toBeInTheDocument();
  });

  test('shows a fallback error message', () => {
    auth.login.mockImplementation((e, p, ok, err) => err({}));
    renderLogin();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByText("We couldn't log you in. Please try again later.")).toBeInTheDocument();
  });

  test('[FE-07] shows the server error message (reads axios-style error.response.data)', () => {
    auth.login.mockImplementation((e, p, ok, err) => err({ error: 'Unauthorized', message: 'Invalid credentials.' }));
    renderLogin();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByText('Invalid credentials.')).toBeInTheDocument();
  });

  test('switches to signup', () => {
    const setOpenLogin = renderLogin();
    userEvent.click(screen.getByText('Sign up'));
    expect(setOpenLogin).toHaveBeenCalledWith(false, true);
  });

  test('close button closes', () => {
    const setOpenLogin = renderLogin();
    userEvent.click(screen.getByText('Close'));
    expect(setOpenLogin).toHaveBeenCalledWith(false);
  });

  test('Google login forwards the credential and closes on success', () => {
    auth.loginWithGoogle.mockImplementation((cred, ok) => ok(PROFILE));
    const setOpenLogin = renderLogin();
    userEvent.click(screen.getByText('Google success'));
    expect(auth.loginWithGoogle).toHaveBeenCalledWith({ credential: 'google-credential' }, expect.any(Function),
      expect.any(Function), { remember: false });
    expect(setOpenLogin).toHaveBeenCalledWith(false);
  });

  test('Google login errors are shown', () => {
    auth.loginWithGoogle.mockImplementation((cred, ok, err) => err({ message: 'User not found. Please sign up first.' }));
    renderLogin();
    userEvent.click(screen.getByText('Google success'));
    expect(screen.getByText('User not found. Please sign up first.')).toBeInTheDocument();
  });

  test('"Forgot your password?" swaps in the reset form (no login footer) and comes back keeping "Remember me"', () => {
    renderLogin();
    userEvent.click(screen.getByRole('checkbox', { name: 'Remember me' }));
    userEvent.click(screen.getByText('Forgot your password?'));
    expect(screen.getByText("Enter your email and we'll send you a link to choose a new password.")).toBeInTheDocument();
    expect(screen.queryByRole('checkbox', { name: 'Remember me' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Log in' })).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Back to log in' }));
    expect(screen.getByRole('checkbox', { name: 'Remember me' })).toBeChecked();
  });

  test('a Google login error without a message shows the fallback', () => {
    auth.loginWithGoogle.mockImplementation((cred, ok, err) => err({}));
    renderLogin();
    userEvent.click(screen.getByText('Google success'));
    expect(screen.getByText("We couldn't log you in with Google. Please try again later.")).toBeInTheDocument();
  });

  test('Google widget failure is shown', () => {
    renderLogin();
    userEvent.click(screen.getByText('Google failure'));
    expect(screen.getByText("We couldn't log you in with Google. Please try again later.")).toBeInTheDocument();
  });
});

describe('Signup', () => {
  const renderSignup = () => {
    const setOpenSignup = vi.fn();
    const signup = vi.fn();
    render(<Signup setOpenSignup={setOpenSignup} signup={signup} />);
    return { setOpenSignup, signup };
  };

  const fill = ({ password = 'pw123456', confirm = 'pw123456', terms = true, dob = '1990-06-15' } = {}) => {
    if (dob) fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: dob } });
    userEvent.type(screen.getByLabelText('Name'), 'Ada');
    userEvent.type(screen.getByLabelText('Email'), 'ada@example.com');
    userEvent.type(screen.getByLabelText('Password'), password);
    userEvent.type(screen.getByLabelText('Confirm password'), confirm);
    if (terms) userEvent.click(screen.getByLabelText('I agree to the Terms and Conditions and the Privacy Policy'));
    userEvent.click(screen.getByText('I am not a robot'));
  };

  // B-061: a problem is shown under its field (aria-invalid, described by the message) and linked from the summary.
  const expectFieldError = (label, message) => {
    const field = screen.getByLabelText(label);
    expect(field).toHaveAttribute('aria-invalid', 'true');
    expect(field.getAttribute('aria-describedby')).toContain(`${field.id}-error`);
    expect(document.getElementById(`${field.id}-error`)).toHaveTextContent(message);
    expect(screen.getByRole('link', { name: message })).toHaveAttribute('href', `#${field.id}`);
  };
  const TERMS = 'I agree to the Terms and Conditions and the Privacy Policy';

  test('rejects mismatching passwords', () => {
    const { signup } = renderSignup();
    fill({ confirm: 'other' });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expectFieldError('Confirm password', "The passwords don't match.");
    expect(signup).not.toHaveBeenCalled();
  });

  test('requires agreeing with terms', () => {
    const { signup } = renderSignup();
    fill({ terms: false });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expectFieldError(TERMS, 'Please agree to the Terms and Conditions.');
    expect(signup).not.toHaveBeenCalled();
  });

  test('submits the form and stores the profile', () => {
    const { signup, setOpenSignup } = renderSignup();
    signup.mockImplementation((data, ok) => ok(PROFILE));
    fill();
    userEvent.click(screen.getByLabelText('Send me CoreSync news'));
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup).toHaveBeenCalledWith(expect.objectContaining({
      name: 'Ada', email: 'ada@example.com', password: 'pw123456', date_of_birth: '1990-06-15T00:00:00',
      agreed_with_terms: true, subscribed_to_news: true, altcha: 'altcha-payload', website: '',
    }), expect.any(Function), expect.any(Function));
    expect(auth.setProfile).toHaveBeenCalledWith(PROFILE);
    expect(setOpenSignup).toHaveBeenCalledWith(false);
  });

  test('[BR-19] invite-only beta: the code is asked for, required, prefilled from the link and sent', () => {
    useInviteRequired.mockReturnValue(true);
    inviteFromLink.mockReturnValue('FAMILY');
    const { signup } = renderSignup();
    const field = screen.getByLabelText('Invite code');
    expect(field).toHaveValue('FAMILY');
    expect(screen.getByText('CoreSync is in a private beta. Enter the code from your invitation.')).toBeInTheDocument();
    userEvent.clear(field);
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expectFieldError('Invite code', 'Enter your invite code.');
    expect(signup).not.toHaveBeenCalled();
    userEvent.type(field, ' friends ');
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup).toHaveBeenCalledWith(expect.objectContaining({ invite_code: 'friends' }), expect.any(Function), expect.any(Function));
    useInviteRequired.mockReturnValue(false);
    inviteFromLink.mockReturnValue('');
  });

  test('[BR-19] open sign-up: no invite field and no code sent', () => {
    const { signup } = renderSignup();
    expect(screen.queryByLabelText('Invite code')).not.toBeInTheDocument();
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup.mock.calls[0][0]).not.toHaveProperty('invite_code');
  });

  test('shows signup errors', () => {
    const { signup } = renderSignup();
    signup.mockImplementation((data, ok, err) => err({ message: 'User with this email already exists, please login instead.' }));
    fill();
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(screen.getByText('User with this email already exists, please login instead.')).toBeInTheDocument();
  });

  test('switches to login', () => {
    const { setOpenSignup } = renderSignup();
    userEvent.click(screen.getByText('Log in'));
    expect(setOpenSignup).toHaveBeenCalledWith(false, true);
  });

  test('Google sign-up skips name, email and password and sends only the ID token (I-04.14)', () => {
    const { signup } = renderSignup();
    userEvent.click(screen.getByText('Google success'));
    expect(screen.getByText(/Signing up with Google/)).toHaveTextContent('No password needed.');
    expect(screen.queryByLabelText('Password')).toBeNull();
    expect(screen.queryByLabelText('Confirm password')).toBeNull();
    expect(screen.queryByLabelText('Email')).toBeNull();
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: '1990-06-15' } });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup).not.toHaveBeenCalled();            // terms and bot check are still required
    expectFieldError(TERMS, 'Please agree to the Terms and Conditions.');
    userEvent.click(screen.getByLabelText('I agree to the Terms and Conditions and the Privacy Policy'));
    userEvent.click(screen.getByText('I am not a robot'));
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    const payload = signup.mock.calls[0][0];
    expect(payload.google_credential).toBe('google-credential');
    expect(payload).not.toHaveProperty('password');
    expect(payload).not.toHaveProperty('email');
  });

  test('Google sign-up can be undone, and a widget failure is shown', () => {
    renderSignup();
    userEvent.click(screen.getByText('Google failure'));
    expect(screen.getByText("We couldn't sign you up with Google. Please try again later.")).toBeInTheDocument();
    userEvent.click(screen.getByText('Google success'));
    userEvent.click(screen.getByRole('button', { name: 'Use email and password instead' }));
    expect(screen.getByLabelText('Password')).toBeInTheDocument();
  });

  test('googleIdentity reads name and email from an ID token, and survives junk', () => {
    // A real JWT payload: UTF-8 JSON, base64url without padding.
    const utf8 = String.fromCharCode(...new TextEncoder().encode(JSON.stringify({ name: 'Zo\u00eb', email: 'z@example.com' })));
    const payload = btoa(utf8).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
    expect(googleIdentity(`h.${payload}.s`)).toEqual({ name: 'Zo\u00eb', email: 'z@example.com' });
    expect(googleIdentity('not-a-jwt')).toEqual({ name: '', email: '' });
  });

  test('[FE-10/I-13.11] the date of birth is required, never defaulted to today, and under-16s are told kindly', () => {
    const { signup } = renderSignup();
    fill({ dob: null });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expectFieldError('Date of birth', 'Please enter your date of birth.');
    expect(signup).not.toHaveBeenCalled();
    const sixteenTomorrow = new Date();
    sixteenTomorrow.setFullYear(sixteenTomorrow.getFullYear() - 16);
    sixteenTomorrow.setDate(sixteenTomorrow.getDate() + 1);
    const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: iso(sixteenTomorrow) } });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(document.getElementById('dob-error')).toHaveTextContent(/CoreSync is for people aged 16 and over/);
    expect(signup).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: '1990-06-15' } });
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup.mock.calls[0][0].date_of_birth).toBe('1990-06-15T00:00:00');
    expect(signup.mock.calls[0][0]).not.toHaveProperty('source');
  });

  test('the date of birth is a native date field with birthday autofill', () => {
    renderSignup();
    expect(screen.getByLabelText('Date of birth')).toHaveAttribute('type', 'date');
    expect(screen.getByLabelText('Date of birth')).toHaveAttribute('autocomplete', 'bday');
  });

  test.each([
    [{ email: 'not-an-email' }, 'Enter a valid email address.', 'Email'],
    [{ password: 'short', confirm: 'short' }, 'Use at least 8 characters.', 'Password'],
    [{ name: '' }, 'Enter your name.', 'Name'],
  ])('client-side validation %#', (override, message, label) => {
    const { signup } = renderSignup();
    const values = { name: 'Ada', email: 'ada@example.com', password: 'pw123456', confirm: 'pw123456', ...override };
    if (values.name) userEvent.type(screen.getByLabelText('Name'), values.name);
    userEvent.type(screen.getByLabelText('Email'), values.email);
    userEvent.type(screen.getByLabelText('Password'), values.password);
    userEvent.type(screen.getByLabelText('Confirm password'), values.confirm);
    userEvent.click(screen.getByLabelText('I agree to the Terms and Conditions and the Privacy Policy'));
    userEvent.click(screen.getByText('I am not a robot'));
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expectFieldError(label, message);
    expect(signup).not.toHaveBeenCalled();
  });

  test('[B-061] all problems are listed at once, each next to its field; fixing one clears it', () => {
    const { signup } = renderSignup();
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(signup).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Please fix these 5 problems:');
    expectFieldError('Name', 'Enter your name.');
    expectFieldError('Email', 'Enter a valid email address.');
    expectFieldError('Password', 'Use at least 8 characters.');
    expectFieldError('Date of birth', 'Please enter your date of birth.');
    expectFieldError(TERMS, 'Please agree to the Terms and Conditions.');
    expect(screen.getByLabelText('Name')).toHaveFocus();
    userEvent.type(screen.getByLabelText('Name'), 'Ada');
    expect(screen.getByLabelText('Name')).not.toHaveAttribute('aria-invalid');
    expect(screen.queryByRole('link', { name: 'Enter your name.' })).toBeNull();
  });

  test('[FE-10/I-13.08] Signup cannot be submitted before the bot check passes', () => {
    const { signup } = renderSignup();
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: '1990-06-15' } });
    userEvent.type(screen.getByLabelText('Name'), 'Ada');
    userEvent.type(screen.getByLabelText('Email'), 'ada@example.com');
    userEvent.type(screen.getByLabelText('Password'), 'pw123456');
    userEvent.type(screen.getByLabelText('Confirm password'), 'pw123456');
    userEvent.click(screen.getByLabelText('I agree to the Terms and Conditions and the Privacy Policy'));
    userEvent.click(screen.getByRole('button', { name: 'Sign up' }));
    expect(screen.getByRole('status')).toHaveTextContent("One moment, we're checking you're not a bot.");
    expect(signup).not.toHaveBeenCalled();
    userEvent.click(screen.getByText('I am not a robot'));   // B-060: sent by itself once the check passes
    return waitFor(() => expect(signup).toHaveBeenCalledWith(expect.objectContaining({ altcha: 'altcha-payload' }),
      expect.any(Function), expect.any(Function)));
  });

  test('[B-060] a solution with an issued time waits the server minimum, then sends once without a second click', () => {
    const salt = 'abc?expires=2000000000&issued=1999999400&';
    const payload = btoa(JSON.stringify({ algorithm: 'SHA-256', challenge: 'x', number: 1, salt, signature: 's' }));
    expect(botCheckReadyAt(payload, 1000)).toBe(1000 + MIN_FILL_MS + 250);
    expect(botCheckReadyAt('altcha-payload', 1000)).toBe(1000);
    expect(botCheckReadyAt(btoa(JSON.stringify({ salt: 'abc' })), 1000)).toBe(1000);
  });
});
