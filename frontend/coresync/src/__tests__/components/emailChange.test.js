// B-018: changing the email in Settings waits for the link sent to the new address; the current one stays in use.
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Settings from '../../components/Settings';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const renderSettings = (profile) => {
  const auth = { profile, setProfile: vi.fn(), updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
  render(<Settings setOpenSettings={vi.fn()} tab="account" />);   // I-05.16: email lives in Account
  return auth;
};

describe('Settings › email change (B-018)', () => {
  test('saving a new address says where the link went and keeps the current address in the field', async () => {
    const auth = renderSettings(PROFILE);
    const field = screen.getByLabelText('Email');
    userEvent.clear(field);
    userEvent.type(field, 'new@example.com');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const [, , update, onSuccess] = auth.updateProfile.mock.calls[0];
    expect(update.email).toBe('new@example.com');
    act(() => onSuccess({ ...PROFILE, pending_email: 'new@example.com' }));
    expect(await screen.findByText(`Check new@example.com for a confirmation link. Your email stays ${PROFILE.email} until you confirm.`))
      .toBeInTheDocument();
    expect(field).toHaveValue(PROFILE.email);
  });

  test('a pending change can be cancelled', async () => {
    const auth = renderSettings({ ...PROFILE, pending_email: 'new@example.com' });
    expect(screen.getByText('Waiting for you to confirm new@example.com.')).toBeInTheDocument();
    fetch.mockReturnValue(jsonResponse({ cancelled: true }));
    userEvent.click(screen.getByRole('button', { name: 'Cancel change' }));
    await waitFor(() => expect(auth.setProfile).toHaveBeenCalledWith(expect.objectContaining({ pending_email: null })));
    // The Account tab also loads security status (MFA, passkeys): pick the cancel call out.
    const [url, init] = fetch.mock.calls.find(([u]) => u.endsWith('/pending-email'));
    expect(url).toBe(`http://api.test/api/v1/users/${PROFILE._id}/pending-email`);
    expect(init.method).toBe('DELETE');
    expect(await screen.findByText('Email change cancelled.')).toBeInTheDocument();
  });
});
