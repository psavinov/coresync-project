import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import DialogShell from '../../components/common/DialogShell';
import userEvent from '@testing-library/user-event';
import { ForgotPasswordForm, PasswordResetLanding } from '../../components/PasswordReset';
import { MemoryRouter } from 'react-router-dom';
import { jsonResponse } from '../../test-utils';

describe('ForgotPasswordForm (I-05.06)', () => {
  test('sends the email and shows the neutral confirmation', async () => {
    fetch.mockReturnValue(jsonResponse({ sent: true, message: 'If an account exists for this email, we sent a link to reset the password.' }));
    render(<ForgotPasswordForm onBack={() => {}} />);
    userEvent.type(screen.getByLabelText('Email'), 'ada@example.com');
    userEvent.click(screen.getByRole('button', { name: 'Send link' }));
    expect(await screen.findByText(/If an account exists/)).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/auth/forgot');
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ email: 'ada@example.com' });
  });
});

describe('PasswordResetLanding (I-05.06)', () => {
  afterEach(() => window.history.replaceState(null, '', '/'));

  test('nothing on other paths', () => {
    const { container } = render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    expect(container).toBeEmptyDOMElement();
  });

  test('resets the password with the link token', async () => {
    window.history.replaceState(null, '', '/reset-password?token=tok123');
    fetch.mockReturnValueOnce(jsonResponse({ valid: true })).mockReturnValue(jsonResponse({ reset: true }));
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    expect(window.location.pathname).toBe('/');
    userEvent.type(await screen.findByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(screen.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(await screen.findByText(/Your password was changed/)).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/auth/reset/check');
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ token: 'tok123' });
    expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ token: 'tok123', password: 'brand-New-passphrase-7' });
  });

  test('validates locally and shows server errors', async () => {
    window.history.replaceState(null, '', '/reset-password?token=t');
    fetch.mockReturnValueOnce(jsonResponse({ valid: true }));
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    userEvent.type(await screen.findByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(screen.getByLabelText('Confirm new password'), 'different-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(screen.getByText("The passwords don't match.")).toBeInTheDocument();
    expect(fetch).toHaveBeenCalledTimes(1);   // only the link check
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'This link is invalid or has expired.' }, { ok: false, status: 400 }));
    userEvent.clear(screen.getByLabelText('Confirm new password'));
    userEvent.type(screen.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(await screen.findByText('This link is invalid or has expired.')).toBeInTheDocument();
  });

  test('[B-063] a used or broken link says so on open and offers a new one', async () => {
    window.history.replaceState(null, '', '/reset-password?token=used');
    fetch.mockReturnValueOnce(jsonResponse({ error: 'Bad Request', code: 'INVALID_LINK', message: 'x' }, { ok: false, status: 400 }));
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    expect(screen.getByRole('status')).toHaveTextContent('Checking your link…');
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByLabelText('New password')).toBeNull();
    const again = screen.getByRole('button', { name: 'Request a new link' });
    await waitFor(() => expect(again).toHaveFocus());
    userEvent.click(again);
    expect(screen.getByLabelText('Email')).toBeInTheDocument();          // the "forgot password" form
  });

  test('if the link check itself fails (offline), the form still shows', async () => {
    window.history.replaceState(null, '', '/reset-password?token=t');
    fetch.mockReturnValueOnce(jsonResponse({ error: 'Service Unavailable' }, { ok: false, status: 503 }));
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    expect(await screen.findByLabelText('New password')).toBeInTheDocument();
  });

  test('forgot-password link opens the request form', () => {
    window.history.replaceState(null, '', '/forgot-password');
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    expect(screen.getByRole('button', { name: 'Send link' })).toBeInTheDocument();
  });
});

describe('focus in the reset dialogs (B-033)', () => {
  afterEach(() => window.history.replaceState(null, '', '/'));

  test('forgot password: email on open, again after an error; Back once sent', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ message: 'Too many requests' }, { ok: false, status: 429 }))
      .mockReturnValueOnce(jsonResponse({ sent: true, message: 'Sent.' }));
    render(<DialogShell labelledBy="t"><h2 id="t">Forgot</h2><ForgotPasswordForm onBack={() => {}} /></DialogShell>);
    const email = screen.getByLabelText('Email');
    expect(email).toHaveFocus();
    userEvent.type(email, 'ada@example.com');
    const send = screen.getByRole('button', { name: 'Send link' });
    send.focus();
    userEvent.click(send);
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toHaveFocus();
    userEvent.click(screen.getByRole('button', { name: 'Send link' }));
    expect(await screen.findByText('Sent.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Back to log in' })).toHaveFocus();
  });

  test('reset link: new password on open and after an error, Log in when done (DS-22)', async () => {
    window.history.replaceState(null, '', '/reset-password?token=t');
    fetch.mockReturnValueOnce(jsonResponse({ valid: true })).mockReturnValue(jsonResponse({ reset: true }));
    render(<MemoryRouter><PasswordResetLanding /></MemoryRouter>);
    await waitFor(() => expect(screen.getByLabelText('New password')).toHaveFocus());
    userEvent.type(screen.getByLabelText('New password'), 'short');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(screen.getByLabelText('New password')).toHaveFocus();
    userEvent.clear(screen.getByLabelText('New password'));
    userEvent.type(screen.getByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(screen.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(await screen.findByText(/Your password was changed/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Log in' })).toHaveFocus();
  });
});
