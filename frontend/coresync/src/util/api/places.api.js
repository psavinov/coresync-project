import { request } from './client';

/** City autocomplete (I-05.15): `{items: [{id, name, country, admin1, population}]}`, most populous first. */
export function searchPlacesAPICall(token, q, { country, lang } = {}) {
  const params = new URLSearchParams({ q });
  if (country) params.set('country', country);
  if (lang) params.set('lang', lang);
  return request('GET', `/places?${params}`, { token });
}

export function getPlaceAPICall(token, id, lang) {
  return request('GET', `/places/${encodeURIComponent(id)}${lang ? `?lang=${lang}` : ''}`, { token });
}
