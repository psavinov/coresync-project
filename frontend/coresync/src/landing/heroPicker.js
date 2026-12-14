import { HERO_IMAGES } from './heroImages';

/**
 * Random hero per theme (DS-25). One index (0–4) per browser session picks the image in the active theme's set; the
 * sets are ordered so the same index is a matching pair (L1↔D1, L2↔D5, L3↔D2, L4↔D3, L5↔D4), so a theme switch keeps
 * the mood. A new session avoids the index the last one showed. Storage holds only that index (cookie notice:
 * "small app states"); it fails soft when storage is blocked.
 */
export const HERO_ORDER = { light: ['L1', 'L2', 'L3', 'L4', 'L5'], dark: ['D1', 'D5', 'D2', 'D3', 'D4'] };
export const SESSION_KEY = 'coresync.hero';
export const LAST_KEY = 'coresync.heroLast';
const COUNT = HERO_ORDER.light.length;
const BY_ID = Object.fromEntries(HERO_IMAGES.map((image) => [image.id, image]));

export function cryptoRandom() {
  return crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;
}

const read = (storage, key) => {
  try { return storage?.getItem(key) ?? null; } catch { return null; }
};
const write = (storage, key, value) => {
  try { storage?.setItem(key, String(value)); } catch { /* storage blocked: the choice lasts for this page only */ }
};
const validIndex = (value) => (value !== null && /^[0-4]$/.test(value) ? Number(value) : null);

/** The session's hero index: stored for the session, else random, never the previous session's index. */
export function pickHeroIndex({ session, local, random = cryptoRandom } = {}) {
  const stored = validIndex(read(session, SESSION_KEY));
  if (stored !== null) return stored;
  const last = validIndex(read(local, LAST_KEY));
  const candidates = [...Array(COUNT).keys()].filter((i) => i !== last);
  const index = candidates[Math.min(candidates.length - 1, Math.floor(random() * candidates.length))];
  write(session, SESSION_KEY, index);
  write(local, LAST_KEY, index);
  return index;
}

/** A pin (image id like "L3", or an index "0"–"4") → index, or null. */
export function pinnedIndex(pin) {
  if (pin == null || pin === '') return null;
  if (validIndex(String(pin)) !== null) return Number(pin);
  const image = BY_ID[String(pin).toUpperCase()];
  return image ? HERO_ORDER[image.theme].indexOf(image.id) : null;
}

/** The image for a theme and index. */
export function heroFor(theme, index) {
  const set = HERO_ORDER[theme === 'dark' ? 'dark' : 'light'];
  return BY_ID[set[((index % COUNT) + COUNT) % COUNT]];
}

/**
 * Index for this page view. Order: `?hero=` where allowed (dev and test builds only), then the build-time pin
 * (VITE_HERO_FIXED: campaigns, and the visual suite's stable default), then Save-Data (the first image, no rotation),
 * then the session pick.
 */
export function resolveHeroIndex({ fixed, query, allowQuery, saveData, session, local, random } = {}) {
  const pinned = (allowQuery ? pinnedIndex(query) : null) ?? pinnedIndex(fixed);
  if (pinned !== null) return pinned;
  if (saveData) return 0;
  return pickHeroIndex({ session, local, random });
}
