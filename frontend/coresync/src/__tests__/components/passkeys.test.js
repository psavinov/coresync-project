import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Login from '../../components/Login';
import Passkeys from '../../components/Passkeys';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../util/api/passkey.api';
import {
  base64urlToBuffer, bufferToBase64url, creationOptions, credentialToJSON, isCancelled, requestOptions,
} from '../../util/webauthn';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/passkey.api');

const PROFILE = { _id: 'u1', name: 'Ann', email: 'ann@example.com', token: 'tok' };
const PASSKEY = { id: 'p1', name: 'MacBook', created_at: '2026-12-01T10:00:00Z', last_used_at: null, synced: true };

function enableWebAuthn() {
  window.PublicKeyCredential = function PublicKeyCredential() {};
  navigator.credentials = { create: vi.fn(), get: vi.fn() };
}

afterEach(() => {
  delete window.PublicKeyCredential;
  delete navigator.credentials;
});

describe('webauthn helpers (I-13.20)', () => {
  test('base64url round trip', () => {
    const bytes = new Uint8Array([0, 250, 251, 252, 253, 254, 255, 62, 63]);
    const text = bufferToBase64url(bytes.buffer);
    expect(text).not.toMatch(/[+/=]/);
    expect(new Uint8Array(base64urlToBuffer(text))).toEqual(bytes);
  });

  test('options from JSON get binary challenge, user id and descriptors', () => {
    const created = creationOptions({ challenge: 'AQID', user: { id: 'BAU', name: 'a' }, excludeCredentials: [{ id: 'Bg', type: 'public-key' }] });
    expect(new Uint8Array(created.challenge)).toEqual(new Uint8Array([1, 2, 3]));
    expect(new Uint8Array(created.user.id)).toEqual(new Uint8Array([4, 5]));
    expect(new Uint8Array(created.excludeCredentials[0].id)).toEqual(new Uint8Array([6]));
    expect(requestOptions({ challenge: 'AQID' }).allowCredentials).toEqual([]);
  });

  test('credential to JSON (assertion) when the browser has no toJSON', () => {
    const buf = (...b) => new Uint8Array(b).buffer;
    const json = credentialToJSON({
      id: 'Bw', rawId: buf(7), type: 'public-key', authenticatorAttachment: 'platform',
      response: { clientDataJSON: buf(1), authenticatorData: buf(2), signature: buf(3), userHandle: buf(4) },
      getClientExtensionResults: () => ({}),
    });
    expect(json).toEqual({ id: 'Bw', rawId: 'Bw', type: 'public-key', authenticatorAttachment: 'platform', clientExtensionResults: {},
      response: { clientDataJSON: 'AQ', authenticatorData: 'Ag', signature: 'Aw', userHandle: 'BA' } });
    expect(isCancelled({ name: 'NotAllowedError' })).toBe(true);
    expect(isCancelled(new Error('x'))).toBe(false);
  });
});

describe('sign in with a passkey (I-13.20)', () => {
  let auth;
  beforeEach(() => {
    auth = { login: vi.fn(), loginWithGoogle: vi.fn(), loginWithPasskey: vi.fn(), profile: null };
    useAuth.mockReturnValue(auth);
  });

  test('hidden when the browser has no WebAuthn', () => {
    render(<Login setOpenLogin={vi.fn()} />);
    expect(screen.queryByRole('button', { name: 'Use a passkey' })).toBeNull();
  });

  test('signs in and closes; a cancelled browser dialog shows nothing; a failure explains', () => {
    enableWebAuthn();
    const setOpenLogin = vi.fn();
    auth.loginWithPasskey.mockImplementationOnce((ok) => ok({ _id: 'u1', token: 't' }));
    render(<Login setOpenLogin={setOpenLogin} />);
    userEvent.click(screen.getByRole('button', { name: 'Use a passkey' }));
    expect(setOpenLogin).toHaveBeenCalledWith(false);

    auth.loginWithPasskey.mockImplementationOnce((ok, err) => err({ name: 'NotAllowedError', message: 'cancelled' }));
    userEvent.click(screen.getByRole('button', { name: 'Use a passkey' }));
    expect(screen.queryByRole('alert')).toBeNull();

    auth.loginWithPasskey.mockImplementationOnce((ok, err) => err({ code: 'PASSKEY_INVALID' }));
    userEvent.click(screen.getByRole('button', { name: 'Use a passkey' }));
    expect(screen.getByText(/couldn't log you in with a passkey/)).toBeInTheDocument();
  });

  test('[I-05.22] sends the "Remember me" choice', () => {
    enableWebAuthn();
    auth.loginWithPasskey.mockImplementation((ok, err) => err({ name: 'NotAllowedError' }));   // form stays up
    render(<Login setOpenLogin={vi.fn()} />);
    userEvent.click(screen.getByRole('button', { name: 'Use a passkey' }));
    expect(auth.loginWithPasskey).toHaveBeenLastCalledWith(expect.any(Function), expect.any(Function), { remember: false });
    userEvent.click(screen.getByRole('checkbox', { name: 'Remember me' }));
    userEvent.click(screen.getByRole('button', { name: 'Use a passkey' }));
    expect(auth.loginWithPasskey).toHaveBeenLastCalledWith(expect.any(Function), expect.any(Function), { remember: true });
  });
});

describe('passkeys in settings (I-13.20)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn() });
    api.listPasskeysAPICall.mockResolvedValue({ items: [PASSKEY] });
  });

  test('lists passkeys; add is off without WebAuthn', async () => {
    render(<Passkeys />, FEEDBACK);
    expect(await screen.findByText('MacBook')).toBeInTheDocument();
    expect(screen.getByText(/not used yet/)).toBeInTheDocument();
    expect(screen.getByText("This browser doesn't support passkeys.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add a passkey' })).toBeDisabled();
    expect(await axeViolations(document.body)).toEqual([]);
  });

  test('adds a passkey and offers to name it', async () => {
    enableWebAuthn();
    api.addPasskey.mockResolvedValue({ ...PASSKEY, id: 'p2', name: 'Passkey' });
    api.renamePasskeyAPICall.mockResolvedValue({ ...PASSKEY, id: 'p2', name: 'Phone' });
    render(<Passkeys />, FEEDBACK);
    await screen.findByText('MacBook');
    userEvent.click(screen.getByRole('button', { name: 'Add a passkey' }));
    const input = await screen.findByLabelText('Passkey name');
    expect(api.addPasskey).toHaveBeenCalledWith('u1', 'tok', 'Passkey');
    userEvent.clear(input);
    userEvent.type(input, 'Phone');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Phone')).toBeInTheDocument();
    expect(api.renamePasskeyAPICall).toHaveBeenCalledWith('u1', 'tok', 'p2', 'Phone');
  });

  test('a cancelled browser dialog is not an error', async () => {
    enableWebAuthn();
    api.addPasskey.mockRejectedValue(Object.assign(new Error('x'), { name: 'NotAllowedError' }));
    render(<Passkeys />, FEEDBACK);
    await screen.findByText('MacBook');
    userEvent.click(screen.getByRole('button', { name: 'Add a passkey' }));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Add a passkey' })).toBeEnabled());
    expect(screen.queryByText("We couldn't add the passkey.")).toBeNull();
  });

  test('removes after confirming', async () => {
    api.deletePasskeyAPICall.mockResolvedValue(null);
    render(<Passkeys />, FEEDBACK);
    await screen.findByText('MacBook');
    userEvent.click(screen.getByRole('button', { name: 'Remove MacBook' }));
    userEvent.click(await screen.findByRole('button', { name: 'Remove' }));
    await waitFor(() => expect(screen.queryByText('MacBook')).toBeNull());
    expect(api.deletePasskeyAPICall).toHaveBeenCalledWith('u1', 'tok', 'p1');
  });
});
