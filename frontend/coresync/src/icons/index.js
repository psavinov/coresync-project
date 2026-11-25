import React from 'react';
import { createLucideIcon } from 'lucide-react';

/**
 * CoreSync domain icons (I-09.11, plans/09 §9.5): 24 px grid, round caps/joins, currentColor, built with
 * Lucide's factory so they take the same props (size, strokeWidth, className, aria-*) and sit natively beside
 * Lucide glyphs. Shapes are the plan's sketches; a designer's final art can replace the paths 1:1.
 * Use them through <Icon name="value" /> etc. (components/common/Icon.js registers them).
 */
export const CUSTOM_STROKE_WIDTH = 1.75;

const dot = (cx, cy, r, key) => ['circle', { cx: String(cx), cy: String(cy), r: String(r), fill: 'currentColor', stroke: 'none', key }];

export const ValueIcon = createLucideIcon('cs-value', [
  ['path', { d: 'M12 21s-9-5.4-9-11.5A5 5 0 0 1 12 6.6a5 5 0 0 1 9 2.9C21 15.6 12 21 12 21z', key: 'a' }],
  dot(12, 11.5, 1.8, 'b'),
]);

export const GoalIcon = createLucideIcon('cs-goal', [
  ['circle', { cx: '11', cy: '13', r: '7', key: 'a' }],
  ['circle', { cx: '11', cy: '13', r: '3', key: 'b' }],
  ['path', { d: 'M11 13l8-8M15 5h4v4', key: 'c' }],
]);

export const SubGoalIcon = createLucideIcon('cs-sub-goal', [
  ['circle', { cx: '7', cy: '7', r: '3', key: 'a' }],
  ['circle', { cx: '17', cy: '17', r: '3', key: 'b' }],
  ['path', { d: 'M7 10v2a5 5 0 0 0 5 5h2', key: 'c' }],
]);

export const ActionIcon = createLucideIcon('cs-action', [
  ['rect', { x: '4', y: '4', width: '16', height: '16', rx: '4', key: 'a' }],
  ['path', { d: 'M8.5 12.5l2.5 2.5 4.5-5', key: 'b' }],
]);

export const AlignmentIcon = createLucideIcon('cs-alignment', [
  ['path', { d: 'M19.5 9A8 8 0 0 0 5.6 6.6M4.5 15a8 8 0 0 0 13.9 2.4', key: 'a' }],
  ['path', { d: 'M5 3v4h4M19 21v-4h-4', key: 'b' }],
  dot(12, 12, 2, 'c'),
]);

export const StretchIcon = createLucideIcon('cs-stretch', [
  ['path', { d: 'M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z', key: 'a' }],
]);

export const StreakIcon = createLucideIcon('cs-streak', [
  ['path', { d: 'M12 21a6 6 0 0 0 6-6c0-4-3-6-4-10-1 2-3 3-4 5-1-1-1.5-2-1.5-3C6 9 6 12 6 15a6 6 0 0 0 6 6z', key: 'a' }],
  ['path', { d: 'M9.5 15.5l1.8 1.8 3.2-3.6', key: 'b' }],
]);

export const TodayIcon = createLucideIcon('cs-today', [
  ['path', { d: 'M3 18h18M7 18a5 5 0 0 1 10 0M12 7V4M5.6 10.6 3.5 8.5M18.4 10.6l2.1-2.1', key: 'a' }],
]);

export const CommunityIcon = createLucideIcon('cs-community', [
  ['circle', { cx: '7', cy: '8', r: '3', key: 'a' }],
  ['circle', { cx: '17', cy: '8', r: '3', key: 'b' }],
  ['path', { d: 'M2.5 20a4.5 4.5 0 0 1 9 0M12.5 20a4.5 4.5 0 0 1 9 0', key: 'c' }],
  ['path', { d: 'M12 12.5l.7 1.5 1.6.3-1.2 1.1.3 1.6-1.4-.8-1.4.8.3-1.6-1.2-1.1 1.6-.3z', fill: 'currentColor', stroke: 'none', key: 'd' }],
]);

const LADDER_STEPS = ['M4 20h4v-5H4z', 'M10 20h4v-9h-4z', 'M16 20h4V5h-4z'];

/** Targets ladder (min / target / stretch): steps up to `level` (0–3) are filled. */
export const TargetsLadderIcon = React.forwardRef(function TargetsLadderIcon(
  { level = 0, size = 24, strokeWidth = CUSTOM_STROKE_WIDTH, className = '', ...rest }, ref,
) {
  return (
    <svg
      ref={ref}
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`lucide lucide-cs-targets-ladder ${className}`.trim()}
      data-level={level}
      {...rest}
    >
      {LADDER_STEPS.map((d, i) => <path key={d} d={d} fill={i < level ? 'currentColor' : 'none'} />)}
      {rest.children}
    </svg>
  );
});

/** name → component, merged into the <Icon> registry. */
export const CUSTOM_ICONS = {
  value: ValueIcon,
  goal: GoalIcon,
  'sub-goal-branch': SubGoalIcon,
  action: ActionIcon,
  alignment: AlignmentIcon,
  stretch: StretchIcon,
  streak: StreakIcon,
  today: TodayIcon,
  community: CommunityIcon,
  'targets-ladder': TargetsLadderIcon,
};
