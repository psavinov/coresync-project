import { request, withCallbacks } from './client';
import { createCredential, getCredential } from '../webauthn';

/** Passkeys (I-13.20). Listing and renaming need a session; adding and removing a recent login (REAUTH_REQUIRED). */
export function listPasskeysAPICall(userId, token) {
  return request('GET', `/users/${userId}/passkeys`, { token });
}

/** The whole registration ceremony: options → browser dialog → verify. Resolves to the new passkey. */
export async function addPasskey(userId, token, name) {
  const { state, options } = await request('POST', `/users/${userId}/passkeys/options`, { token });
  const credential = await createCredential(options);
  return request('POST', `/users/${userId}/passkeys`, { token, body: { state, credential, name } });
}

export function renamePasskeyAPICall(userId, token, passkeyId, name) {
  return request('PATCH', `/users/${userId}/passkeys/${passkeyId}`, { token, body: { name } });
}

export function deletePasskeyAPICall(userId, token, passkeyId) {
  return request('DELETE', `/users/${userId}/passkeys/${passkeyId}`, { token });
}

/** Sign-in ceremony with a discoverable passkey; answers the usual session response. */
export function passkeyLoginAPICall(successCallback, errorCallback) {
  const run = async () => {
    const { state, options } = await request('POST', '/auth/passkey/options');
    const credential = await getCredential(options);
    return request('POST', '/auth/passkey', { body: { state, credential } });
  };
  return withCallbacks(run(), successCallback, errorCallback);
}
