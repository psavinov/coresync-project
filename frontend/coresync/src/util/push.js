// @ts-check
/**
 * Browser notifications (Web Push, I-11.15). This browser subscribes with the server's key and registers as a `web`
 * device; the server pushes what the user's notification preferences allow, and public/sw.js shows it.
 *
 * `coresync.push` = {user, device} says who turned it on here, so another account on the same browser never inherits
 * it. The permission dialog opens only from `enablePush()`, which is only called from a tap.
 */
import { apiCall } from './api/typed';
import { activeLanguage } from '../i18n';

const KEY = 'coresync.push';
const OFFER_KEY = 'coresync.pushOffer';          // 'due' after the first reminder, 'done' once answered
export const OFFER_EVENT = 'coresync:push-offer';
export const OPEN_MESSAGE = 'open-url';          // from sw.js: a tapped notification while the app is open

/** @returns {{ user: string, device: string } | null} */
function readState() {
  try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; }
}

/** @param {string} key @param {string | null} value */
function write(key, value) {
  try { if (value === null) localStorage.removeItem(key); else localStorage.setItem(key, value); } catch { /* private mode */ }
}

const isIos = () => /iPad|iPhone|iPod/.test(navigator.userAgent)
  || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);         // iPadOS says it's a Mac

/** 'ok', 'install' (iPhone and iPad: only from the Home Screen), 'blocked' (denied in the browser) or 'unsupported'. */
export function pushSupport() {
  if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return 'unsupported';
  if (!('PushManager' in window) || !('Notification' in window)) return isIos() ? 'install' : 'unsupported';
  return Notification.permission === 'denied' ? 'blocked' : 'ok';
}

/** @param {{ _id: string } | null | undefined} profile */
export function isPushOn(profile) {
  return !!profile && readState()?.user === profile._id && pushSupport() === 'ok' && Notification.permission === 'granted';
}

/** The server's key, or null when browser notifications are off there. */
export const pushKey = () => apiCall('get', '/api/v1/push/config', {})
  .then((/** @type {any} */ config) => (config?.enabled ? config.public_key : null));

/** @param {string} text base64url */
function keyBytes(text) {
  const raw = atob(text.replace(/-/g, '+').replace(/_/g, '/'));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

/** @param {PushSubscription} subscription @param {Uint8Array} key */
function madeFor(subscription, key) {
  const used = subscription.options?.applicationServerKey;
  if (!used) return true;
  const bytes = new Uint8Array(used);
  return bytes.length === key.length && bytes.every((byte, i) => byte === key[i]);
}

/** Subscribe this browser (again, when the server's key changed) and register it. @param {any} profile @param {string} publicKey */
async function register(profile, publicKey) {
  const worker = await navigator.serviceWorker.getRegistration();
  if (!worker) throw new Error('no service worker');
  const key = keyBytes(publicKey);
  let subscription = await worker.pushManager.getSubscription();
  if (subscription && !madeFor(subscription, key)) {
    await subscription.unsubscribe();
    subscription = null;
  }
  subscription = subscription || await worker.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
  const { endpoint, keys } = subscription.toJSON();
  const device = /** @type {any} */ (await apiCall('post', '/api/v1/users/{user_id}/devices', {
    path: { user_id: profile._id }, token: profile.token,
    body: /** @type {any} */ ({ platform: 'web', token: endpoint, keys: { p256dh: keys?.p256dh, auth: keys?.auth }, locale: activeLanguage() }),
  }));
  write(KEY, JSON.stringify({ user: profile._id, device: device._id }));
}

/**
 * Turn browser notifications on. Call it from a tap: browsers (Safari, Firefox) only then open their dialog.
 * @param {any} profile @returns {Promise<'on' | 'refused' | 'unavailable'>}
 */
export async function enablePush(profile) {
  if (await Notification.requestPermission() !== 'granted') return 'refused';
  const key = await pushKey();
  if (!key) return 'unavailable';
  await register(profile, key);
  return 'on';
}

/** Turn them off here: the server forgets this browser first, then the browser drops its subscription. @param {any} profile */
export async function disablePush(profile) {
  const device = readState()?.device;
  if (device) {
    await apiCall('delete', '/api/v1/users/{user_id}/devices/{device_id}',
      { path: { user_id: profile._id, device_id: device }, token: profile.token })
      .catch((error) => { if (error?.status !== 404) throw error; });
  }
  write(KEY, null);
  const worker = await navigator.serviceWorker.getRegistration();
  await (await worker?.pushManager.getSubscription())?.unsubscribe();
}

/** On start: signing in again made a new session, or the server has a new key, so register again. @param {any} profile */
export async function syncPush(profile) {
  if (!profile?.token || !isPushOn(profile)) return;
  const key = await pushKey();
  if (key) await register(profile, key);
}

/** A reminder was just set: offer browser notifications, once. */
export function reminderSet() {
  try { if (localStorage.getItem(OFFER_KEY)) return; } catch { return; }
  write(OFFER_KEY, 'due');
  window.dispatchEvent(new Event(OFFER_EVENT));
}

export function offerIsDue() {
  try { return localStorage.getItem(OFFER_KEY) === 'due'; } catch { return false; }
}

export const offerAnswered = () => write(OFFER_KEY, 'done');
