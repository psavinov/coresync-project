import i18n from '../../i18n';

/**
 * Server error → message in the user's language (I-01.10/I-01.11, docs/api/error-codes.md).
 * `errors.<code>` when the catalogue has it, else the server's English `message`, else a generic text.
 * VALIDATION_ERROR is spelled out per field from the templates (`errors.validation.<rule>`).
 */
export function fieldMessage({ field, rule, params = {} }) {
  const leaf = String(field || 'body').split('.').pop();
  const name = i18n.t(`errors:field.${leaf}`, { defaultValue: leaf });
  const key = i18n.exists(`errors:validation.${rule}`) ? rule : 'other';
  return i18n.t(`errors:validation.${key}`, { ...params, field: name });
}

/** `{ field: message }` for a VALIDATION_ERROR body (empty otherwise). */
export function fieldErrors(data) {
  if (data?.code !== 'VALIDATION_ERROR' || !Array.isArray(data.fields)) return {};
  return Object.fromEntries(data.fields.map((f) => [String(f.field).split('.').pop(), fieldMessage(f)]));
}

export function toUserMessage(data, fallback) {
  const code = data?.code;
  if (code === 'VALIDATION_ERROR' && Array.isArray(data.fields) && data.fields.length) {
    return data.fields.map(fieldMessage).join(' ');
  }
  if (code && /^[A-Z][A-Z0-9_]+$/.test(code) && i18n.exists(`errors:${code}`)) return i18n.t(`errors:${code}`);
  return data?.message || fallback || i18n.t('errors:generic');
}
