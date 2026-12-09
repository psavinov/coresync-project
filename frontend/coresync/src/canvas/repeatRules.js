// Keys are the backend's canonical rule names (FE-02, backend BE-11).
export const RECURRENCE_RULES = {
  daily: { rrule: 'RRULE:FREQ=DAILY' },
  weekly: { rrule: 'RRULE:FREQ=WEEKLY' },
  'bi-weekly': { rrule: 'RRULE:FREQ=WEEKLY;INTERVAL=2' },
  monthly: { rrule: 'RRULE:FREQ=MONTHLY' },
  yearly: { rrule: 'RRULE:FREQ=YEARLY' },
};

const RULE_ALIASES = { biweekly: 'bi-weekly', biWeekly: 'bi-weekly', bi_weekly: 'bi-weekly' };

export function normalizeRepeatRule(rule) {
  const canonical = RULE_ALIASES[rule] || rule;
  return RECURRENCE_RULES[canonical] ? canonical : 'daily';
}
