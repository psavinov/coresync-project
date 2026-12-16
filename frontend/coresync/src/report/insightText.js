/**
 * The one-line text for a report insight (I-02.14): `report:code.<code>` with the server's params (`count`, falling back to
 * the number of entities, and `days`)
 * so plurals and numbers come out right in every language. `t` must be bound to the `report` namespace.
 */
export function insightText(t, insight) {
  const { count, days, first } = insight.params || {};
  if (insight.code === 'ACTION_NEVER_DONE') {          // RP-03: names the most planned one, counts the rest
    const n = typeof count === 'number' ? count : insight.entity_ids?.length || 0;
    if (!first) return t('code.action_never_done_count', { count: n, days });
    const text = t('code.action_never_done', { title: first.title || '', expected: first.expected, days });
    return n > 1 ? `${text} ${t('code.action_never_done_more', { count: n - 1 })}` : text;
  }
  const params = { count: typeof count === 'number' ? count : Math.max(1, insight.entity_ids?.length || 0) };
  if (typeof days === 'number') params.days = days;
  return t(`code.${insight.code.toLowerCase()}`, { ...params, defaultValue: insight.code });
}
