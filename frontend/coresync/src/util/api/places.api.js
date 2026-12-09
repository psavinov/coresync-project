// @ts-check
import { apiCall } from './typed';

/**
 * City autocomplete (I-05.15): `{items: [{id, name, country, admin1, population}]}`, most populous first.
 * @param {string} token @param {string} q @param {{ country?: string, lang?: string }} [options]
 */
export function searchPlacesAPICall(token, q, { country, lang } = {}) {
  return apiCall('get', '/api/v1/places', { query: { q, country: country || undefined, lang: lang || undefined }, token });
}

export function getPlaceAPICall(token, id, lang) {
  return apiCall('get', '/api/v1/places/{place_id}', { path: { place_id: id }, query: { lang: lang || undefined }, token });
}
