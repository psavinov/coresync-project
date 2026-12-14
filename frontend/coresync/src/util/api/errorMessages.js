import i18n from '../../i18n';

/**
 * Server error → message in the user's language (I-01.10/I-01.11, docs/api/error-codes.md).
 * `errors.<code>` when the catalogue has it, else the server's English `message`, else a generic text.
 * VALIDATION_ERROR is spelled out per field from the templates (`errors.validation.<rule>`).
 */
export function fieldMessage({ field, rule, params = {} }) {
  const leaf = String(field || 'body').split('.').pop();
  const name = i18n.t(`errors:field.${leaf}`, { defaultValue: leaf });
  // B-071: "at least 1 character" is just "required" (and reads better in every language)
  const effective = rule === 'min_length' && Number(params.min) === 1 ? 'required' : rule;
  const key = i18n.exists(`errors:validation.${effective}`) ? effective : 'other';
  return i18n.t(`errors:validation.${key}`, { ...params, field: name });
}

/** `{ field: message }` for a VALIDATION_ERROR body (empty otherwise). */
export function fieldErrors(data) {
  if (data?.code !== 'VALIDATION_ERROR' || !Array.isArray(data.fields)) return {};
  return Object.fromEntries(data.fields.map((f) => [String(f.field).split('.').pop(), fieldMessage(f)]));
}

// --- plan limits (I-07.13) ----------------------------------------------------------------------------------------

const slug = (key) => String(key || '').replace(/\./g, '_');

/** Localized name of a feature or limit key (`errors:plan.features.<key_with_underscores>`). */
export function featureName(key) {
  return i18n.t(`errors:plan.features.${slug(key)}`, { defaultValue: i18n.t('errors:plan.generic_feature') });
}

/** Localized plan name (`errors:plan.names.<id>`), else the server's name. */
function planName(upgrade) {
  if (!upgrade) return '';
  return i18n.t(`errors:plan.names.${upgrade.plan}`, { defaultValue: upgrade.plan_name || upgrade.plan });
}

/** "Advanced: up to 25." / "Premium: no limit." / "<feature> is available on Advanced." ('' without a hint). */
export function upgradeSentence(feature, upgrade, kind = 'bool') {
  if (!upgrade) return '';
  const plan = planName(upgrade);
  if (kind === 'limit' || 'limit' in upgrade) {
    return upgrade.limit === null || upgrade.limit === undefined
      ? i18n.t('errors:plan.unlimited_on', { plan })
      : i18n.t('errors:plan.more_on', { plan, limit: upgrade.limit });
  }
  return i18n.t('errors:plan.available_on', { feature: featureName(feature), plan });
}

function formatResets(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(i18n.language || 'en', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

/** The full message for a FEATURE_NOT_AVAILABLE / LIMIT_REACHED body, or null for anything else. */
export function planMessage(data) {
  if (data?.code === 'FEATURE_NOT_AVAILABLE') {
    return data.upgrade
      ? upgradeSentence(data.feature, data.upgrade, 'bool')
      : i18n.t('errors:plan.feature_off', { feature: featureName(data.feature) });
  }
  if (data?.code === 'LIMIT_REACHED') {
    const feature = featureName(data.feature);
    const first = data.resets_at
      ? i18n.t('errors:plan.limit_period', { feature, limit: data.limit, resets: formatResets(data.resets_at) })
      : i18n.t('errors:plan.limit_total', { feature, limit: data.limit });
    const more = upgradeSentence(data.feature, data.upgrade, 'limit');
    return more ? `${first} ${more}` : first;
  }
  return null;
}

export function toUserMessage(data, fallback) {
  const code = data?.code;
  const plan = planMessage(data);
  if (plan) return plan;
  if (code === 'VALIDATION_ERROR' && Array.isArray(data.fields) && data.fields.length) {
    return data.fields.map(fieldMessage).join(' ');
  }
  if (code && /^[A-Z][A-Z0-9_]+$/.test(code) && i18n.exists(`errors:${code}`)) return i18n.t(`errors:${code}`);
  return data?.message || fallback || i18n.t('errors:generic');
}
