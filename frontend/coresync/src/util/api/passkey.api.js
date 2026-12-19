// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';
import { createCredential, getCredential } from '../webauthn';

const PASSKEYS = /** @type {const} */ ('/api/v1/users/{user_id}/passkeys');
const PASSKEY = /** @type {const} */ ('/api/v1/users/{user_id}/passkeys/{passkey_id}');

/** Passkeys (I-13.20). Listing and renaming need a session; adding and removing a recent login (REAUTH_REQUIRED). */
export function listPasskeysAPICall(userId, token) {
  return apiCall('get', PASSKEYS, { path: { user_id: userId }, token });
}

/** The whole registration ceremony: options → browser dialog → verify. Resolves to the new passkey. */
export async function addPasskey(userId, token, name) {
  const { state, options } = /** @type {any} */ (await apiCall('post', '/api/v1/users/{user_id}/passkeys/options',
    { path: { user_id: userId }, token }));
  const credential = await createCredential(options);
  return apiCall('post', PASSKEYS, { path: { user_id: userId }, token, body: { state, credential, name } });
}

export function renamePasskeyAPICall(userId, token, passkeyId, name) {
  return apiCall('patch', PASSKEY, { path: { user_id: userId, passkey_id: passkeyId }, token, body: { name } });
}

export function deletePasskeyAPICall(userId, token, passkeyId) {
  return apiCall('delete', PASSKEY, { path: { user_id: userId, passkey_id: passkeyId }, token });
}

/** Sign-in ceremony with a discoverable passkey; answers the usual session response. `remember` as for loginAPICall. */
export function passkeyLoginAPICall(successCallback, errorCallback, options = {}) {
  const { remember } = options;
  const run = async () => {
    const { state, options } = /** @type {any} */ (await apiCall('post', '/api/v1/auth/passkey/options'));
    const credential = await getCredential(options);
    const body = typeof remember === 'boolean' ? { state, credential, remember } : { state, credential };
    return apiCall('post', '/api/v1/auth/passkey', { body });
  };
  return withCallbacks(run(), successCallback, errorCallback);
}
