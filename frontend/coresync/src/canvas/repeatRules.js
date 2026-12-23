// Keys are the backend's canonical rule names (FE-02, backend BE-11).
export const REPEAT_RULES = ['daily', 'weekly', 'bi-weekly', 'monthly', 'yearly'];

const RULE_ALIASES = { biweekly: 'bi-weekly', biWeekly: 'bi-weekly', bi_weekly: 'bi-weekly' };

export function normalizeRepeatRule(rule) {
  const canonical = RULE_ALIASES[rule] || rule;
  return REPEAT_RULES.includes(canonical) ? canonical : 'daily';
}
