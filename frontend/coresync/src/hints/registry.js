/**
 * Contextual tips (T2), the closed catalogue (DS-20; UX-Hints.md §6). The backend accepts only these ids
 * (backend/src/util/ui_hints.py HINT_IDS; a backend test keeps both lists equal, in this order).
 *
 * Each tip: where it sits (`anchor`, for people), when it's useful (`trigger`, enforced by the screen through
 * `<Hint when>`), the copy keys (`hints:<id>.title|body`) and what retires it (`retire`, the screen calls
 * `done(id)` when that happens).
 */
/** The help page slug for a tip, or null. */
export const hintHelp = (id) => HINTS.find((hint) => hint.id === id)?.help || null;

export const HINTS = [
  {
    id: 'values.reorder',
    help: 'values',   // DS-21: help page linked from the tip
    anchor: 'Values grid, above the cards',
    trigger: '≥ 2 values, second visit to Values',
    retire: 'reordered once',
  },
  {
    id: 'goal.targets',
    help: 'targets',   // DS-21: help page linked from the tip
    anchor: 'Goal editor › Targets',
    trigger: 'first goal editor opened',
    retire: 'first goal saved with ≥ 1 level',
  },
  {
    id: 'today.swipe',
    anchor: 'Today, above the first action row (touch screens only)',
    trigger: 'first Today with ≥ 1 action due',
    retire: 'first check-in (any method)',
  },
  {
    id: 'map.overview',
    anchor: 'Map view',
    trigger: 'first open',
    retire: 'an item selected once',
  },
  {
    id: 'community.privacy',
    help: 'community-safety',   // DS-21: help page linked from the tip
    anchor: 'Community, above the sections',
    trigger: 'first open',
    retire: 'privacy settings opened or the tip dismissed',
  },
  {
    id: 'settings.tips',
    anchor: 'Settings › Appearance › Show tips',
    trigger: 'after the user dismissed 3 tips',
    retire: 'seen once',
    once: true,
  },
];

export const HINT_IDS = HINTS.map((hint) => hint.id);
