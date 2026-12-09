import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AccountSecurity, { DeleteAccount, ExportData, PasswordSection, SessionsList } from '../../components/AccountSecurity';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const SESSIONS = [
  { id: 's1', current: true, user_agent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) Gecko/20100101 Firefox/133.0', last_used_at: '2026-11-25T10:00:00', created_at: '2026-11-20T10:00:00' },
  { id: 's2', current: false, user_agent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18.0 Mobile Safari/604.1', last_used_at: '2026-11-24T10:00:00', created_at: '2026-11-19T10:00:00' },
];

// B-009: the form lives in its own dialog, opened from a short Password section.
const openPasswordDialog = () => {
  render(<PasswordSection />);
  userEvent.click(screen.getByRole('button', { name: 'Change password' }));
  return within(screen.getByRole('dialog', { name: 'Change password' }));
};

describe('Change password (I-05.07, B-009)', () => {
  test('the section only shows a button; the form opens in a dialog with focus on the first field', () => {
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn() });
    render(<PasswordSection />);
    expect(screen.queryByLabelText('Current password')).toBeNull();
    const button = screen.getByRole('button', { name: 'Change password' });
    userEvent.click(button);
    const dialog = screen.getByRole('dialog', { name: 'Change password' });
    expect(dialog).toHaveClass('cs-dialog');
    expect(dialog.parentElement).toBe(document.body);   // portalled out of the scrolling tab area
    expect(within(dialog).getByLabelText('Current password')).toHaveFocus();
    fireEvent.keyDown(dialog, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Change password' })).toBeNull();
    expect(button).toHaveFocus();
  });

  test('changes the password and stores the fresh token', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, setProfile });
    fetch.mockReturnValue(jsonResponse({ ...PROFILE, token: 'new-token' }));
    const dialog = openPasswordDialog();
    userEvent.type(dialog.getByLabelText('Current password'), 'old-password');
    userEvent.type(dialog.getByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(dialog.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(dialog.getByRole('button', { name: 'Change password' }));
    expect(await dialog.findByText(/Password changed/)).toBeInTheDocument();
    expect(setProfile).toHaveBeenCalledWith(expect.objectContaining({ token: 'new-token' }));
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/users/u1/password');
    expect(JSON.parse(init.body)).toEqual({ current_password: 'old-password', new_password: 'brand-New-passphrase-7' });
    expect(screen.getByRole('dialog', { name: 'Change password' })).toHaveFocus();   // B-033: the fields are gone
    userEvent.click(dialog.getAllByRole('button', { name: 'Close' }).at(-1));   // the footer's Close (after success)
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Change password' })).toBeNull());
  });

  test('mismatch and server errors', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn() });
    const dialog = openPasswordDialog();
    userEvent.type(dialog.getByLabelText('Current password'), 'x');
    userEvent.type(dialog.getByLabelText('New password'), 'brand-New-passphrase-7');
    userEvent.type(dialog.getByLabelText('Confirm new password'), 'nope');
    userEvent.click(dialog.getByRole('button', { name: 'Change password' }));
    expect(dialog.getByText("The passwords don't match.")).toBeInTheDocument();
    expect(dialog.getByLabelText('Current password')).toHaveFocus();   // B-033
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'Your current password is incorrect.' }, { ok: false, status: 400 }));
    userEvent.clear(dialog.getByLabelText('Confirm new password'));
    userEvent.type(dialog.getByLabelText('Confirm new password'), 'brand-New-passphrase-7');
    userEvent.click(dialog.getByRole('button', { name: 'Change password' }));
    expect(await dialog.findByText('Your current password is incorrect.')).toBeInTheDocument();
    expect(dialog.getByLabelText('Current password')).toHaveFocus();   // B-033: not <body> after the request
  });

  test('Cancel closes the dialog', () => {
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn() });
    const dialog = openPasswordDialog();
    userEvent.click(dialog.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog', { name: 'Change password' })).toBeNull();
  });

  test('the Security tab lists Password, sessions and Delete account', () => {
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn(), logout: vi.fn() });
    fetch.mockReturnValue(jsonResponse(SESSIONS));
    render(<AccountSecurity />);
    expect(screen.getByRole('heading', { name: 'Password' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: "Where you're logged in" })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Delete account' })).toBeInTheDocument();
  });
});

describe('SessionsList (I-05.08)', () => {
  test('lists sessions with readable device names and revokes another one', async () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, logout });
    fetch.mockReturnValueOnce(jsonResponse(SESSIONS))
      .mockReturnValueOnce(jsonResponse({ revoked: 's2', current: false }))
      .mockReturnValueOnce(jsonResponse([SESSIONS[0]]));
    render(<SessionsList />);
    expect(await screen.findByText('Firefox on macOS')).toBeInTheDocument();
    expect(screen.getByText('Safari on iOS')).toBeInTheDocument();
    expect(screen.getByText('This device')).toBeInTheDocument();
    userEvent.click(screen.getAllByRole('button', { name: 'Log out' })[1]);
    await waitFor(() => expect(screen.queryByText('Safari on iOS')).toBeNull());
    expect(fetch.mock.calls[1][0]).toBe('http://api.test/api/v1/users/u1/sessions/s2');
    expect(logout).not.toHaveBeenCalled();
  });

  test('revoking this device logs out', async () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, logout });
    fetch.mockReturnValueOnce(jsonResponse([SESSIONS[0]])).mockReturnValueOnce(jsonResponse({ revoked: 's1', current: true }));
    render(<SessionsList />);
    userEvent.click(await screen.findByRole('button', { name: 'Log out' }));
    await waitFor(() => expect(logout).toHaveBeenCalled());
  });

  test('load error', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn() });
    fetch.mockReturnValue(jsonResponse({ error: 'Internal Server Error', message: 'boom' }, { ok: false, status: 500 }));
    render(<SessionsList />);
    expect(await screen.findByText('boom')).toBeInTheDocument();
  });
});

describe('DeleteAccount (I-05.09)', () => {
  test('re-authenticates with the password, deletes and logs out', async () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, has_password: true }, logout });
    fetch.mockReturnValue(jsonResponse({ _id: 'u1' }));
    render(<DeleteAccount />);
    userEvent.click(screen.getByRole('button', { name: 'Delete account' }));
    const dialog = screen.getByRole('dialog', { name: 'Delete your account?' });
    expect(screen.getByRole('button', { name: 'Delete forever' })).toBeDisabled();
    userEvent.type(screen.getByLabelText('Current password'), 'secret123');
    userEvent.click(screen.getByRole('button', { name: 'Delete forever' }));
    await waitFor(() => expect(logout).toHaveBeenCalled());
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/users/u1');
    expect(init.method).toBe('DELETE');
    expect(JSON.parse(init.body)).toEqual({ password: 'secret123' });
    expect(dialog).toBeInTheDocument();
  });

  test('Google-only accounts confirm with their email; errors are shown', async () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, has_password: false }, logout });
    fetch.mockReturnValue(jsonResponse({ code: 'CONFIRMATION_MISMATCH', message: 'x' }, { ok: false, status: 400 }));
    render(<DeleteAccount />);
    userEvent.click(screen.getByRole('button', { name: 'Delete account' }));
    expect(screen.getByLabelText(/Type your email/)).toHaveFocus();
    userEvent.type(screen.getByLabelText(/Type your email/), 'wrong@example.com');
    userEvent.click(screen.getByRole('button', { name: 'Delete forever' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('That doesn’t match your account email.');
    expect(screen.getByLabelText(/Type your email/)).toHaveFocus();   // B-033
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ confirm_email: 'wrong@example.com' });
    expect(logout).not.toHaveBeenCalled();
    userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });
});

describe('Download my data (I-05.10)', () => {
  const zipResponse = () => Promise.resolve({
    ok: true, status: 200,
    headers: { get: (name) => (name === 'Content-Disposition' ? 'attachment; filename="coresync-data-2026-12-02.zip"' : null) },
    blob: () => Promise.resolve(new Blob(['PK'], { type: 'application/zip' })),
  });

  test('downloads the ZIP with the server file name', async () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    fetch.mockReturnValue(zipResponse());
    URL.createObjectURL = vi.fn(() => 'blob:zip');
    URL.revokeObjectURL = vi.fn();
    const clicked = [];
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function record() { clicked.push(this.download); });
    render(<ExportData />);
    userEvent.click(screen.getByRole('button', { name: 'Download my data' }));
    expect(await screen.findByText('Your download has started.')).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toMatch(/\/users\/u1\/export$/);
    expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Bearer jwt-token');
    expect(clicked).toEqual(['coresync-data-2026-12-02.zip']);
    click.mockRestore();
  });

  test('a server error is shown next to the button', async () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    fetch.mockReturnValue(jsonResponse({ code: 'EXPORT_TOO_LARGE', error: 'Payload Too Large', message: 'x' }, { ok: false, status: 413 }));
    render(<ExportData />);
    userEvent.click(screen.getByRole('button', { name: 'Download my data' }));
    expect(await screen.findByText(/too large to download here/)).toBeInTheDocument();
  });

  test('is part of Settings › Security', () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    fetch.mockReturnValue(jsonResponse([]));
    render(<AccountSecurity />);
    expect(screen.getByRole('heading', { name: 'Download my data' })).toBeInTheDocument();
  });
});
