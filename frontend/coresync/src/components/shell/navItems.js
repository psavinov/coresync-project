/**
 * Primary app navigation (I-04.02, plans/04 §4.2): the header shows Today · Values · Report on desktop, the
 * mobile bottom tab bar adds Profile. `match` decides the active item from the pathname, so a goal screen
 * (/app/goals/:id) counts as Values.
 */
export const APP_NAV = [
  { key: 'today', to: '/app', labelKey: 'nav.today', icon: 'calendar-check', match: (path) => /^\/app\/?$/.test(path) },
  { key: 'values', to: '/app/values', labelKey: 'nav.values', icon: 'heart', match: (path) => /^\/app\/(values|goals)(\/|$)/.test(path) },
  { key: 'report', to: '/app/report', labelKey: 'nav.report', icon: 'report', match: (path) => /^\/app\/report(\/|$)/.test(path) },
  { key: 'profile', to: '/settings', labelKey: 'nav.profile', icon: 'user', match: (path) => /^\/settings(\/|$)/.test(path), tabOnly: true },
];

/** Header links: everything except Profile, which is the profile menu there. */
export const HEADER_NAV = APP_NAV.filter((item) => !item.tabOnly);

/**
 * What the floating "+" adds on the current screen, or null where it isn't shown: the values grid adds a value,
 * a value's goals add a goal, a goal screen adds a child goal.
 */
export function addTargetFor(path) {
  if (/^\/app\/values\/?$/.test(path)) return { kind: 'value', labelKey: 'fab.add_value' };
  if (/^\/app\/values\/[^/]+\/?$/.test(path)) return { kind: 'goal', labelKey: 'fab.add_goal' };
  if (/^\/app\/goals\/[^/]+\/?$/.test(path)) return { kind: 'child', labelKey: 'fab.add_sub_goal' };
  return null;
}
