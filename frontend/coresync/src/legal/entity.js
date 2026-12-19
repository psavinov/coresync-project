/**
 * The legal entity behind CoreSync: who the controller (GDPR Art. 13(1)(a)) and the service provider (LSSI art. 10)
 * is. Edit `entity.json` (and its twin `backend/src/legal_entity.json`, which a test keeps equal); see
 * docs/legal-entity.md. Legal Markdown uses `{{legal.<key>}}` placeholders, filled in by `fillLegalPlaceholders`.
 */
import entity from './entity.json';

export const LEGAL_ENTITY = entity;

/** "1 Example Street, 00000 Example City, Spain" */
export function formatAddress({ street, postalCode, city, country } = LEGAL_ENTITY.address) {
  return [street, [postalCode, city].filter(Boolean).join(' '), country].filter(Boolean).join(', ');
}

/** Values the `{{legal.<key>}}` placeholders stand for. */
export const LEGAL_PLACEHOLDERS = {
  name: LEGAL_ENTITY.name,
  representative: LEGAL_ENTITY.representative,
  taxId: LEGAL_ENTITY.taxId,
  address: formatAddress(),
  email: LEGAL_ENTITY.email,
};

const escapeHtml = (text) => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** Replace `{{legal.<key>}}` in rendered HTML with the escaped value; an unknown key is an error, never a blank. */
export function fillLegalPlaceholders(html, values = LEGAL_PLACEHOLDERS) {
  return html.replace(/\{\{\s*legal\.(\w+)\s*\}\}/g, (match, key) => {
    if (!(key in values) || values[key] == null || values[key] === '') throw new Error(`Legal placeholder has no value: ${match}`);
    return escapeHtml(values[key]);
  });
}
