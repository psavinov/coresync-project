import { FLAGS, useFlag } from '../../context/useFlag';

/**
 * Primary app navigation (I-04.02, plans/04 §4.2): the header shows Today · Values · Report on desktop, the
 * mobile bottom tab bar adds Profile. `match` decides the active item from the pathname, so a goal screen
 * (/app/goals/:id) counts as Values. `tabLabelKey` (B-109): a shorter label for the narrow bottom tab, where it differs.
 */
export const APP_NAV = [
  { key: 'today', to: '/app', labelKey: 'nav.today', icon: 'calendar-check', match: (path) => /^\/app\/?$/.test(path) },
  { key: 'values', to: '/app/values', labelKey: 'nav.values', icon: 'heart', match: (path) => /^\/app\/(values|goals)(\/|$)/.test(path) },
  { key: 'report', to: '/app/report', labelKey: 'nav.report', icon: 'report', match: (path) => /^\/app\/report(\/|$)/.test(path) },
  // I-06.20: behind the dark `social` rollout flag until the Community section is complete.
  { key: 'community', to: '/app/community', labelKey: 'nav.community', tabLabelKey: 'nav.community_tab', icon: 'community', match: (path) => /^\/app\/community(\/|$)/.test(path), flag: FLAGS.SOCIAL },
  { key: 'profile', to: '/settings', labelKey: 'nav.profile', icon: 'user', match: (path) => /^\/settings(\/|$)/.test(path), tabOnly: true },
];

/** Header links: everything except Profile, which is the profile menu there. */
export const HEADER_NAV = APP_NAV.filter((item) => !item.tabOnly);

/** `items` without those whose rollout flag is off for this user (a flagged item is hidden while flags are unknown). */
export function useVisibleNav(items) {
  const social = useFlag(FLAGS.SOCIAL, false);
  return items.filter((item) => !item.flag || (item.flag === FLAGS.SOCIAL && social === true));
}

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
