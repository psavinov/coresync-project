/**
 * Browser side of passkeys (I-13.20): the server sends WebAuthn options as JSON (base64url for binary fields, as
 * py_webauthn's `options_to_json` writes them); these helpers turn them into `navigator.credentials` calls and the
 * resulting credential back into JSON for the server. Uses the browser's own JSON helpers when it has them.
 */
export function base64urlToBuffer(value) {
  const base64 = value.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (value.length % 4)) % 4);
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
  return bytes.buffer;
}

export function bufferToBase64url(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.length; i += 1) binary += String.fromCharCode(bytes[i]);
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

/** True when this browser can create and use passkeys (WebAuthn in a secure context; localhost counts). */
export function passkeysSupported() {
  return typeof window !== 'undefined' && Boolean(window.PublicKeyCredential)
    && Boolean(navigator.credentials?.create) && window.isSecureContext !== false;
}

const descriptors = (list) => (list || []).map((d) => ({ ...d, id: base64urlToBuffer(d.id) }));

export function creationOptions(json) {
  if (window.PublicKeyCredential?.parseCreationOptionsFromJSON) return window.PublicKeyCredential.parseCreationOptionsFromJSON(json);
  return {
    ...json,
    challenge: base64urlToBuffer(json.challenge),
    user: { ...json.user, id: base64urlToBuffer(json.user.id) },
    excludeCredentials: descriptors(json.excludeCredentials),
  };
}

export function requestOptions(json) {
  if (window.PublicKeyCredential?.parseRequestOptionsFromJSON) return window.PublicKeyCredential.parseRequestOptionsFromJSON(json);
  return { ...json, challenge: base64urlToBuffer(json.challenge), allowCredentials: descriptors(json.allowCredentials) };
}

/** A PublicKeyCredential as the JSON the server verifies (registration or assertion). */
export function credentialToJSON(credential) {
  if (typeof credential.toJSON === 'function') return credential.toJSON();
  const r = credential.response;
  const response = { clientDataJSON: bufferToBase64url(r.clientDataJSON) };
  if (r.attestationObject) {
    response.attestationObject = bufferToBase64url(r.attestationObject);
    if (typeof r.getTransports === 'function') response.transports = r.getTransports();
  } else {
    response.authenticatorData = bufferToBase64url(r.authenticatorData);
    response.signature = bufferToBase64url(r.signature);
    if (r.userHandle) response.userHandle = bufferToBase64url(r.userHandle);
  }
  return {
    id: credential.id,
    rawId: bufferToBase64url(credential.rawId),
    type: credential.type,
    response,
    clientExtensionResults: credential.getClientExtensionResults?.() || {},
    authenticatorAttachment: credential.authenticatorAttachment || undefined,
  };
}

export async function createCredential(optionsJSON) {
  return credentialToJSON(await navigator.credentials.create({ publicKey: creationOptions(optionsJSON) }));
}

export async function getCredential(optionsJSON) {
  return credentialToJSON(await navigator.credentials.get({ publicKey: requestOptions(optionsJSON) }));
}

/** The user closed the browser's passkey dialog (or it timed out): not an error worth showing. */
export function isCancelled(error) {
  return error?.name === 'NotAllowedError' || error?.name === 'AbortError';
}
