// Keys are the backend's canonical rule names (FE-02, backend BE-11).
export const REPEAT_RULES = ['daily', 'weekly', 'bi-weekly', 'monthly', 'yearly'];
const ON_WEEKDAYS = ['weekly', 'bi-weekly'];

const RULE_ALIASES = { biweekly: 'bi-weekly', biWeekly: 'bi-weekly', bi_weekly: 'bi-weekly' };

export function normalizeRepeatRule(rule) {
  const canonical = RULE_ALIASES[rule] || rule;
  return REPEAT_RULES.includes(canonical) ? canonical : 'daily';
}

/** Whether a rule takes weekdays (I-04.31). */
export const hasWeekdays = (rule) => ON_WEEKDAYS.includes(rule);

/** 0 = Monday … 6 = Sunday, as the API counts. */
export const weekdayOf = (date) => (date.getDay() + 6) % 7;

/** The parts that say how often: ["Weekly", "Mon, Wed, Fri"]; the days only when they are set. */
export function repeatParts(t, { repeat_rule: rule, weekdays }) {
  const canonical = normalizeRepeatRule(rule);
  const days = hasWeekdays(canonical) ? (weekdays || []).map((day) => t(`action.editor.weekday_short.${day}`)).join(', ') : '';
  return [t(`action.repeat.${canonical}`), days].filter(Boolean);
}
