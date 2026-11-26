/**
 * Primary app navigation (I-04.02, plans/04 §4.2): the header shows Today · Values · Report on desktop, the
 * mobile bottom tab bar adds Profile. `match` decides the active item from the pathname, so a goal screen
 * (/app/goals/:id) counts as Values.
 */
export const APP_NAV = [
  { key: 'today', to: '/app', label: 'Today', icon: 'calendar-check', match: (path) => /^\/app\/?$/.test(path) },
  { key: 'values', to: '/app/values', label: 'Values', icon: 'heart', match: (path) => /^\/app\/(values|goals)(\/|$)/.test(path) },
  { key: 'report', to: '/app/report', label: 'Report', icon: 'report', match: (path) => /^\/app\/report(\/|$)/.test(path) },
  { key: 'profile', to: '/settings', label: 'Profile', icon: 'user', match: (path) => /^\/settings(\/|$)/.test(path), tabOnly: true },
];

/** Header links: everything except Profile, which is the profile menu there. */
export const HEADER_NAV = APP_NAV.filter((item) => !item.tabOnly);

/**
 * What the floating "+" adds on the current screen, or null where it isn't shown: the values grid adds a value,
 * a value's goals add a goal, a goal screen adds a child goal.
 */
export function addTargetFor(path) {
  if (/^\/app\/values\/?$/.test(path)) return { kind: 'value', label: 'Add value' };
  if (/^\/app\/values\/[^/]+\/?$/.test(path)) return { kind: 'goal', label: 'Add goal' };
  if (/^\/app\/goals\/[^/]+\/?$/.test(path)) return { kind: 'child', label: 'Add child goal' };
  return null;
}
