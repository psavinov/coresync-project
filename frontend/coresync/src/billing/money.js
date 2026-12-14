/** Prices (plan 10): amounts come in minor units (cents) with VAT included; EUR first, USD for US English. */
export const CURRENCIES = ['eur', 'usd'];

/** The currency to show by default: USD for an en-US browser, else EUR (primary market: Spain). */
export function preferredCurrency(locale = typeof navigator !== 'undefined' ? navigator.language : 'en') {
  return /-US$/i.test(locale || '') ? 'usd' : 'eur';
}

/** "€2.99", "2,99 €", "$29.99"; whole amounts without decimals ("€0"). */
export function formatMoney(minor, currency, language) {
  const amount = (minor || 0) / 100;
  return new Intl.NumberFormat(language || 'en', {
    style: 'currency', currency: String(currency || 'eur').toUpperCase(),
    minimumFractionDigits: amount % 1 ? 2 : 0, maximumFractionDigits: 2,
  }).format(amount);
}

/** A plan's price for an interval and currency (minor units), or null when it isn't sold that way. */
export function priceOf(plan, interval, currency) {
  const amounts = plan?.prices?.[interval]?.amounts;
  return amounts && amounts[currency] !== undefined ? amounts[currency] : null;
}
