import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Login from '../../components/Login';
import TwoStepVerification from '../../components/TwoStepVerification';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

describe('login second step (I-13.04)', () => {
  test('asks for the authenticator code, can switch to a recovery code, and closes when done', async () => {
    const auth = { login: vi.fn(), loginWithGoogle: vi.fn(), completeMfaLogin: vi.fn(), profile: null };
    useAuth.mockReturnValue(auth);
    auth.login.mockImplementation((e, p, ok) => ok({ mfa_required: true, mfa_token: 'challenge' }));
    const setOpenLogin = vi.fn();
    render(<Login setOpenLogin={setOpenLogin} />);
    userEvent.type(screen.getByPlaceholderText('Email'), 'ada@example.com');
    userEvent.type(screen.getByPlaceholderText('Password'), 'pw');
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(setOpenLogin).not.toHaveBeenCalled();
    expect(screen.getByRole('heading', { name: 'Two-step verification' })).toBeInTheDocument();
    expect(screen.getByLabelText('6-digit code')).toHaveFocus();                       // B-033: type the code at once

    // Answered after a tick, like a real request: the form unmounts while it runs and comes back with the error.
    auth.completeMfaLogin.mockImplementationOnce((token, proof, ok, fail) => {
      setTimeout(() => fail({ code: 'MFA_INVALID', message: 'That code didn’t work.' }), 0);
    });
    userEvent.type(screen.getByLabelText('6-digit code'), '123456');
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('That code didn’t work.');
    expect(screen.getByLabelText('6-digit code')).toHaveFocus();                       // B-033: retry without a click
    expect(auth.completeMfaLogin.mock.calls[0].slice(0, 2)).toEqual(['challenge', { code: '123456' }]);

    userEvent.click(screen.getByRole('button', { name: 'Use a recovery code instead' }));
    expect(screen.getByLabelText('Recovery code')).toHaveFocus();
    auth.completeMfaLogin.mockImplementationOnce((token, proof, ok) => ok(PROFILE));
    userEvent.type(screen.getByLabelText('Recovery code'), 'ABCD-EFGH-JKLM');
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    expect(auth.completeMfaLogin.mock.calls[1][1]).toEqual({ recovery_code: 'ABCD-EFGH-JKLM' });
    expect(setOpenLogin).toHaveBeenCalledWith(false);
  });

  test('an empty code sends nothing; an expired step goes back to the login form with the fallback message', () => {
    const auth = { login: vi.fn(), loginWithGoogle: vi.fn(), completeMfaLogin: vi.fn(), profile: null };
    useAuth.mockReturnValue(auth);
    auth.login.mockImplementation((e, p, ok) => ok({ mfa_required: true, mfa_token: 'challenge' }));
    render(<Login setOpenLogin={vi.fn()} />);
    userEvent.type(screen.getByPlaceholderText('Email'), 'ada@example.com');
    userEvent.type(screen.getByPlaceholderText('Password'), 'pw');
    userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    userEvent.type(screen.getByLabelText('6-digit code'), '   {enter}');
    expect(auth.completeMfaLogin).not.toHaveBeenCalled();

    auth.completeMfaLogin.mockImplementationOnce((token, proof, ok, fail) => fail({ code: 'MFA_EXPIRED' }));
    userEvent.type(screen.getByLabelText('6-digit code'), '123456{enter}');
    expect(screen.queryByLabelText('6-digit code')).toBeNull();
    expect(screen.getByPlaceholderText('Email')).toBeInTheDocument();
    expect(screen.getByText("We couldn't log you in. Please try again later.")).toBeInTheDocument();
  });

  test('[I-05.22] the second step needs no "Remember me": the first step\'s choice is in the server\'s token', () => {
    const auth = { login: vi.fn(), loginWithGoogle: vi.fn(), completeMfaLogin: vi.fn(), profile: null };
    useAuth.mockReturnValue(auth);
    auth.login.mockImplementation((e, p, ok) => ok({ mfa_required: true, mfa_token: 'challenge' }));
    render(<Login setOpenLogin={vi.fn()} />);
    userEvent.click(screen.getByRole('checkbox', { name: 'Remember me' }));
    userEvent.type(screen.getByPlaceholderText('Email'), 'ada@example.com');
    userEvent.type(screen.getByPlaceholderText('Password'), 'pw{enter}');
    expect(auth.login.mock.calls[0][4]).toEqual({ remember: true });
    expect(screen.queryByRole('checkbox', { name: 'Remember me' })).toBeNull();
    userEvent.type(screen.getByLabelText('6-digit code'), '123456{enter}');
    expect(auth.completeMfaLogin.mock.calls[0]).toHaveLength(4);
  });
});

describe('Settings › Two-step verification (I-13.04)', () => {
  const setProfile = vi.fn();
  beforeEach(() => {
    setProfile.mockReset();
    useAuth.mockReturnValue({ profile: { ...PROFILE, mfa_enabled: false }, setProfile });
  });

  test('turns on: QR and key, confirm with a code, recovery codes shown once', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ enabled: false, recovery_codes_left: 0 }))
      .mockReturnValueOnce(jsonResponse({ secret: 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP', otpauth_uri: 'otpauth://totp/CoreSync:ada?secret=JBSWY3DPEHPK3PXP' }))
      .mockReturnValueOnce(jsonResponse({ recovery_codes: ['AAAA-BBBB-CCCC', 'DDDD-EEEE-FFFF'] }))
      .mockReturnValueOnce(jsonResponse({ enabled: true, recovery_codes_left: 2 }));
    render(<TwoStepVerification />, FEEDBACK);
    const turnOn = await screen.findByRole('button', { name: 'Turn on' });
    await waitFor(() => expect(turnOn).toBeEnabled());   // after the status has loaded
    userEvent.click(turnOn);
    const setup = await screen.findByRole('dialog', { name: 'Set up two-step verification' });
    expect(await within(setup).findByRole('img', { name: 'QR code for your authenticator app' })).toBeInTheDocument();
    expect(within(setup).getByText('JBSW Y3DP EHPK 3PXP JBSW Y3DP EHPK 3PXP')).toBeInTheDocument();
    expect(within(setup).getByRole('button', { name: 'Verify and turn on' })).toBeDisabled();
    userEvent.type(within(setup).getByLabelText('6-digit code'), '123456');
    userEvent.click(within(setup).getByRole('button', { name: 'Verify and turn on' }));
    const codes = await screen.findByRole('dialog', { name: 'Save your recovery codes' });
    expect(within(codes).getByText('AAAA-BBBB-CCCC')).toBeInTheDocument();
    expect(JSON.parse(fetch.mock.calls[2][1].body)).toEqual({ code: '123456' });
    expect(setProfile).toHaveBeenCalledWith(expect.objectContaining({ mfa_enabled: true }));
    userEvent.click(within(codes).getByRole('button', { name: 'I’ve saved them' }));
    expect(await screen.findByText('2 recovery codes left')).toBeInTheDocument();
  });

  test('setup: the code field has focus when the dialog opens and again after a wrong code (B-033)', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ enabled: false, recovery_codes_left: 0 }))
      .mockReturnValueOnce(jsonResponse({ secret: 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP', otpauth_uri: 'otpauth://totp/CoreSync:ada?secret=JBSWY3DPEHPK3PXP' }))
      .mockReturnValueOnce(jsonResponse({ code: 'INVALID_CODE', message: 'That code is not valid.' }, { ok: false, status: 400 }));
    render(<TwoStepVerification />, FEEDBACK);
    const turnOn = await screen.findByRole('button', { name: 'Turn on' });
    await waitFor(() => expect(turnOn).toBeEnabled());
    userEvent.click(turnOn);
    const setup = await screen.findByRole('dialog', { name: 'Set up two-step verification' });
    const code = within(setup).getByLabelText('6-digit code');
    expect(code).toHaveFocus();
    userEvent.type(code, '000000');
    const verify = within(setup).getByRole('button', { name: 'Verify and turn on' });
    verify.focus();
    userEvent.click(verify);
    expect(await within(setup).findByRole('alert')).toBeInTheDocument();
    expect(within(setup).getByLabelText('6-digit code')).toHaveFocus();
  });

  test('[B-081] ?setup=mfa (the staff banner link) opens the setup at once and is removed from the URL', async () => {
    window.history.replaceState(null, '', '/settings/account?setup=mfa');
    fetch.mockReturnValueOnce(jsonResponse({ enabled: false, recovery_codes_left: 0 }))
      .mockReturnValueOnce(jsonResponse({ secret: 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP', otpauth_uri: 'otpauth://totp/CoreSync:ada?secret=JBSWY3DPEHPK3PXP' }));
    try {
      render(<TwoStepVerification />, FEEDBACK);
      expect(await screen.findByRole('dialog', { name: 'Set up two-step verification' })).toBeInTheDocument();
      expect(window.location.search).toBe('');
      expect(window.location.pathname).toBe('/settings/account');
    } finally {
      window.history.replaceState(null, '', '/');
    }
  });

  test('[B-081] without ?setup=mfa nothing starts on its own', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ enabled: false, recovery_codes_left: 0 }));
    render(<TwoStepVerification />, FEEDBACK);
    await waitFor(() => expect(screen.getByRole('button', { name: 'Turn on' })).toBeEnabled());
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  test('turning off asks for confirmation', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, mfa_enabled: true }, setProfile });
    fetch.mockReturnValueOnce(jsonResponse({ enabled: true, recovery_codes_left: 9 }))
      .mockReturnValueOnce(jsonResponse({ enabled: false, recovery_codes_left: 0 }));
    render(<TwoStepVerification />, FEEDBACK);
    expect(await screen.findByText('9 recovery codes left')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Turn off' }));
    const dialog = await screen.findByRole('dialog', { name: 'Turn off' });
    userEvent.click(within(dialog).getByRole('button', { name: 'Turn off' }));
    await waitFor(() => expect(fetch.mock.calls[1][1].method).toBe('DELETE'));
    expect(await screen.findByRole('button', { name: 'Turn on' })).toBeInTheDocument();
    expect(setProfile).toHaveBeenCalledWith(expect.objectContaining({ mfa_enabled: false }));
  });
});
