import { passkeyLoginAPICall } from '../../util/api/passkey.api';
import { apiCall } from '../../util/api/typed';
import { getCredential } from '../../util/webauthn';

vi.mock('../../util/api/typed', () => ({ apiCall: vi.fn() }));
vi.mock('../../util/webauthn', () => ({ createCredential: vi.fn(), getCredential: vi.fn() }));

describe('passkeyLoginAPICall', () => {
  beforeEach(() => {
    apiCall.mockReset();
    apiCall.mockImplementation((method, path) => Promise.resolve(
      path.endsWith('/options') ? { state: 's1', options: { challenge: 'c' } } : { _id: 'u1', token: 't' }));
    getCredential.mockResolvedValue({ id: 'cred' });
  });

  test('[I-05.22] sends the "Remember me" choice with the signed challenge', async () => {
    const ok = vi.fn();
    await passkeyLoginAPICall(ok, vi.fn(), { remember: false });
    expect(getCredential).toHaveBeenCalledWith({ challenge: 'c' });
    expect(apiCall).toHaveBeenLastCalledWith('post', '/api/v1/auth/passkey',
      { body: { state: 's1', credential: { id: 'cred' }, remember: false } });
    expect(ok).toHaveBeenCalledWith({ _id: 'u1', token: 't' });
  });

  test('without a choice the body carries none (the server remembers)', async () => {
    await passkeyLoginAPICall(vi.fn(), vi.fn());
    expect(apiCall).toHaveBeenLastCalledWith('post', '/api/v1/auth/passkey', { body: { state: 's1', credential: { id: 'cred' } } });
  });
});
