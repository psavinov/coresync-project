import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DeleteAccount } from '../../components/AccountSecurity';
import { useAuth } from '../../context/AuthContext';
import { request, setUnauthorizedHandler } from '../../util/api/client';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const REAUTH = jsonResponse({ code: 'REAUTH_REQUIRED', message: 'Please log in again to continue.', error: 'Unauthorized' },
  { ok: false, status: 401 });

describe('re-authentication for sensitive actions (I-13.06)', () => {
  test('a stale session is asked for the password, then the action is retried with the fresh token', async () => {
    const logout = vi.fn();
    const setProfile = vi.fn();
    fetch.mockReturnValueOnce(REAUTH)
      .mockReturnValueOnce(jsonResponse({ ...PROFILE, token: 'fresh' }))
      .mockReturnValueOnce(jsonResponse({ _id: 'u1' }));
    useAuth.mockReturnValue({ profile: { ...PROFILE, has_password: true, token: 'old' }, logout, setProfile });
    render(<DeleteAccount />);
    userEvent.click(screen.getByRole('button', { name: 'Delete account' }));
    userEvent.type(screen.getByLabelText('Current password'), 'secret123');
    userEvent.click(screen.getByRole('button', { name: 'Delete forever' }));
    const dialog = await screen.findByRole('dialog', { name: 'Confirm it’s you' });
    expect(within(dialog).getByLabelText('Current password')).toHaveFocus();   // B-033
    userEvent.type(within(dialog).getByLabelText('Current password'), 'secret123');
    userEvent.click(within(dialog).getByRole('button', { name: 'Confirm' }));
    await waitFor(() => expect(logout).toHaveBeenCalled());
    expect(fetch.mock.calls[1][0]).toBe('http://api.test/api/v1/auth/reauth');
    expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ password: 'secret123' });
    expect(setProfile).toHaveBeenCalledWith(expect.objectContaining({ token: 'fresh' }));
    expect(fetch.mock.calls[2][1].headers.Authorization).toBe('Bearer fresh');
  });

  test('with two-step verification the code is asked too; cancelling leaves things as they were', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, has_password: true, mfa_enabled: true }, logout: vi.fn(), setProfile: vi.fn() });
    fetch.mockReturnValueOnce(REAUTH);
    render(<DeleteAccount />);
    userEvent.click(screen.getByRole('button', { name: 'Delete account' }));
    userEvent.type(screen.getByLabelText('Current password'), 'secret123');
    userEvent.click(screen.getByRole('button', { name: 'Delete forever' }));
    const dialog = await screen.findByRole('dialog', { name: 'Confirm it’s you' });
    expect(within(dialog).getByLabelText('6-digit code')).toBeInTheDocument();
    userEvent.click(within(dialog).getByRole('button', { name: 'Use a recovery code instead' }));
    expect(within(dialog).getByLabelText('Recovery code')).toBeInTheDocument();
    userEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog', { name: 'Confirm it’s you' })).toBeNull();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  test('REAUTH_REQUIRED does not end the session', async () => {
    const onUnauthorized = vi.fn();
    const off = setUnauthorizedHandler(onUnauthorized);
    fetch.mockReturnValueOnce(REAUTH);
    await expect(request('PATCH', '/users/u1', { token: 't', body: {} })).rejects.toMatchObject({ code: 'REAUTH_REQUIRED' });
    expect(onUnauthorized).not.toHaveBeenCalled();
    fetch.mockReturnValueOnce(jsonResponse({ code: 'UNAUTHORIZED', error: 'Unauthorized' }, { ok: false, status: 401 }));
    await expect(request('GET', '/users/u1', { token: 't' })).rejects.toBeTruthy();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    off();
  });
});
