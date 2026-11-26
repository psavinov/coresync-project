import { activeLanguage } from '../i18n';

/** Numbers in the active language's style (I-01.12): 0.5 · 0,5. */
export function formatNumber(value, options = {}, lang = activeLanguage()) {
  if (typeof value !== 'number' || Number.isNaN(value)) return '';
  return new Intl.NumberFormat(lang, options).format(value);
}

/** A 0–1 ratio as a percentage: 0.5 → "50 %" (ru/es) / "50%" (en). */
export function formatPercent(ratio, lang = activeLanguage()) {
  return formatNumber(ratio, { style: 'percent', maximumFractionDigits: 0 }, lang);
}
