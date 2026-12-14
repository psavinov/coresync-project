import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EmailVerificationBanner, VerifyEmailLanding } from '../../components/EmailVerification';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

describe('VerifyEmailLanding (I-05.05)', () => {
  afterEach(() => window.history.replaceState(null, '', '/'));

  test('does nothing on other paths', () => {
    useAuth.mockReturnValue({ profile: null, setProfile: vi.fn() });
    const { container } = render(<VerifyEmailLanding />);
    expect(container).toBeEmptyDOMElement();
    expect(fetch).not.toHaveBeenCalled();
  });

  test('confirms the token, cleans the URL and updates the profile', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, email_verified: false }, setProfile });
    window.history.replaceState(null, '', '/verify-email?token=abc123');
    fetch.mockReturnValue(jsonResponse({ email_verified: true }));
    render(<VerifyEmailLanding />);
    expect(window.location.pathname).toBe('/');
    expect(await screen.findByText('Thanks! Your email address is confirmed.')).toBeInTheDocument();
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/auth/verify-email');
    expect(JSON.parse(init.body)).toEqual({ token: 'abc123' });
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith(expect.objectContaining({ email_verified: true })));
  });

  test('shows the server message for a bad link', async () => {
    useAuth.mockReturnValue({ profile: null, setProfile: vi.fn() });
    window.history.replaceState(null, '', '/verify-email?token=old');
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'This link is invalid or has expired.' }, { ok: false, status: 400 }));
    render(<VerifyEmailLanding />);
    expect(await screen.findByText('This link is invalid or has expired.')).toBeInTheDocument();
    expect(screen.getByText('Log in to get a new one.')).toBeInTheDocument();
  });

  const badLink = () => {
    window.history.replaceState(null, '', '/verify-email?token=used');
    fetch.mockReturnValueOnce(jsonResponse({ error: 'Bad Request', code: 'INVALID_LINK', message: 'x' }, { ok: false, status: 400 }));
  };

  test('[B-062] signed in and unconfirmed: a bad link offers "Resend link", which sends a new one', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, email_verified: false }, setProfile: vi.fn() });
    badLink();
    render(<VerifyEmailLanding />);
    expect(await screen.findByText('This link is invalid or has expired.')).toBeInTheDocument();
    fetch.mockReturnValueOnce(jsonResponse({ email_verified: false, sent: true }));
    userEvent.click(screen.getByRole('button', { name: 'Resend link' }));
    expect(await screen.findByText('Sent! Check your inbox.')).toBeInTheDocument();
    expect(fetch.mock.calls[1][0]).toBe('http://api.test/api/v1/auth/verify-email/resend');
  });

  test('[B-062] signed in and already confirmed: the old link says so instead of "invalid"', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, email_verified: true }, setProfile: vi.fn() });
    badLink();
    render(<VerifyEmailLanding />);
    expect(await screen.findByText('Your email address is already confirmed.')).toBeInTheDocument();
    expect(screen.queryByText('This link is invalid or has expired.')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Resend link' })).toBeNull();
  });
});

describe('email change links (B-018)', () => {
  afterEach(() => window.history.replaceState(null, '', '/'));

  test('the confirm link switches a signed-in profile to the new address', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, pending_email: 'new@example.com' }, setProfile });
    window.history.replaceState(null, '', '/confirm-email?token=tok123');
    fetch.mockReturnValue(jsonResponse({ email: 'new@example.com', email_verified: true }));
    render(<VerifyEmailLanding />);
    expect(window.location.pathname).toBe('/');
    expect(await screen.findByText('Your new email address is confirmed and now in use.')).toBeInTheDocument();
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/auth/email-change/confirm');
    expect(JSON.parse(init.body)).toEqual({ token: 'tok123' });
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith(
      expect.objectContaining({ email: 'new@example.com', pending_email: null, email_verified: true })));
  });

  test('the cancel link works without being signed in', async () => {
    useAuth.mockReturnValue({ profile: null, setProfile: vi.fn() });
    window.history.replaceState(null, '', '/cancel-email-change?token=tok456');
    fetch.mockReturnValue(jsonResponse({ cancelled: true }));
    render(<VerifyEmailLanding />);
    expect(await screen.findByText(/The email change was cancelled/)).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/auth/email-change/cancel');
  });
});

describe('EmailVerificationBanner (I-05.05)', () => {
  test('hidden for verified, unknown or logged-out users', () => {
    for (const profile of [null, PROFILE, { ...PROFILE, email_verified: true }]) {
      useAuth.mockReturnValue({ profile });
      const { container, unmount } = render(<EmailVerificationBanner />);
      expect(container).toBeEmptyDOMElement();
      unmount();
    }
  });

  test('resends the link', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, email_verified: false } });
    fetch.mockReturnValue(jsonResponse({ email_verified: false, sent: true }));
    render(<EmailVerificationBanner />);
    expect(screen.getByText(/We sent a link to/)).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Resend link' }));
    expect(await screen.findByText('Sent! Check your inbox.')).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/auth/verify-email/resend');
    expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Bearer jwt-token');
  });

  test('reports a resend failure', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, email_verified: false } });
    fetch.mockReturnValue(jsonResponse({ error: 'Too Many Requests' }, { ok: false, status: 429 }));
    render(<EmailVerificationBanner />);
    userEvent.click(screen.getByRole('button', { name: 'Resend link' }));
    expect(await screen.findByText(/couldn't send the link/)).toBeInTheDocument();
  });
});
