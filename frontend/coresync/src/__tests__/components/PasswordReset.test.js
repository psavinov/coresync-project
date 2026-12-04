import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ForgotPasswordForm, PasswordResetLanding } from '../../components/PasswordReset';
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
    const { container } = render(<PasswordResetLanding />);
    expect(container).toBeEmptyDOMElement();
  });

  test('resets the password with the link token', async () => {
    window.history.replaceState(null, '', '/reset-password?token=tok123');
    fetch.mockReturnValue(jsonResponse({ reset: true }));
    render(<PasswordResetLanding />);
    expect(window.location.pathname).toBe('/');
    userEvent.type(screen.getByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(screen.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(await screen.findByText(/Your password was changed/)).toBeInTheDocument();
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ token: 'tok123', password: 'brand-New-passphrase-7' });
  });

  test('validates locally and shows server errors', async () => {
    window.history.replaceState(null, '', '/reset-password?token=t');
    render(<PasswordResetLanding />);
    userEvent.type(screen.getByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(screen.getByLabelText('Confirm new password'), 'different-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(screen.getByText("The passwords don't match.")).toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'This link is invalid or has expired.' }, { ok: false, status: 400 }));
    userEvent.clear(screen.getByLabelText('Confirm new password'));
    userEvent.type(screen.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(screen.getByRole('button', { name: 'Save new password' }));
    expect(await screen.findByText('This link is invalid or has expired.')).toBeInTheDocument();
  });

  test('forgot-password link opens the request form', () => {
    window.history.replaceState(null, '', '/forgot-password');
    render(<PasswordResetLanding />);
    expect(screen.getByRole('button', { name: 'Send link' })).toBeInTheDocument();
  });
});
