import React from 'react';
import {
  Bell, BellOff, Ellipsis, Calendar, CalendarCheck, CalendarPlus, ChevronDown, ChevronLeft, ChevronRight, ChevronUp, CircleAlert, CircleCheck,
  Check, CircleHelp, CirclePause, CircleUser, CircleX, FileDown, FileText, Flag, Frown, GitBranchPlus, Heart, Info, Mail, MapPin,
  Globe, GripVertical, KeyRound, LogOut, Menu, Monitor, Moon, Network, PanelLeftClose, PanelLeftOpen, Pencil, Plus, Settings, Smartphone, Smile, Sparkles, SquareArrowOutUpRight, Sun, Trash2, TriangleAlert, X, createLucideIcon,
  Activity, Briefcase, Coins, HeartHandshake, PartyPopper, Sprout, Tag, Users, Minus, TrendingDown, TrendingUp,
} from 'lucide-react';
import { CUSTOM_ICONS, CUSTOM_STROKE_WIDTH } from '../../icons';

// Lucide 1.x dropped brand marks; these are the ISC-licensed shapes from earlier Lucide releases.
const Twitter = createLucideIcon('twitter', [
  ['path', { d: 'M22 4s-.7 2.1-2 3.4c1.6 10-9.4 17.3-18 11.6 2.2.1 4.4-.6 6-2C3 15.5.5 9.6 3 5c2.2 2.6 5.6 4.1 9 4-.9-4.2 4-6.6 7-3.8 1.1 0 3-1.2 3-1.2z', key: 'a' }],
]);
const Facebook = createLucideIcon('facebook', [
  ['path', { d: 'M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z', key: 'a' }],
]);
const Instagram = createLucideIcon('instagram', [
  ['rect', { width: '20', height: '20', x: '2', y: '2', rx: '5', ry: '5', key: 'a' }],
  ['path', { d: 'M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z', key: 'b' }],
  ['line', { x1: '17.5', x2: '17.51', y1: '6.5', y2: '6.5', key: 'c' }],
]);
const Linkedin = createLucideIcon('linkedin', [
  ['path', { d: 'M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z', key: 'a' }],
  ['rect', { width: '4', height: '12', x: '2', y: '9', key: 'b' }],
  ['circle', { cx: '4', cy: '4', r: '2', key: 'c' }],
]);

/** Every icon the app uses, by name. Explicit imports keep the bundle tree-shaken (plans/09 §9.5). */
export const ICONS = {
  alert: CircleAlert,
  'arrow-out': SquareArrowOutUpRight,
  bell: Bell,
  'bell-off': BellOff,
  calendar: Calendar,
  'calendar-check': CalendarCheck,
  'calendar-plus': CalendarPlus,
  check: CircleCheck,
  checkmark: Check,
  'chevron-down': ChevronDown,
  'chevron-left': ChevronLeft,
  'chevron-right': ChevronRight,
  'chevron-up': ChevronUp,
  close: X,
  devices: Smartphone,
  edit: Pencil,
  email: Mail,
  facebook: Facebook,
  'file-pdf': FileDown,
  flag: Flag,
  frown: Frown,
  globe: Globe,
  goals: Network,
  grip: GripVertical,
  help: CircleHelp,
  key: KeyRound,
  heart: Heart,
  info: Info,
  instagram: Instagram,
  linkedin: Linkedin,
  location: MapPin,
  logout: LogOut,
  menu: Menu,
  more: Ellipsis,
  monitor: Monitor,
  moon: Moon,
  pause: CirclePause,
  plus: Plus,
  report: FileText,
  settings: Settings,
  'sidebar-close': PanelLeftClose,
  'sidebar-open': PanelLeftOpen,
  smile: Smile,
  sparkles: Sparkles,
  sun: Sun,
  'sub-goal': GitBranchPlus,
  trash: Trash2,
  'trend-down': TrendingDown,
  'trend-flat': Minus,
  'trend-up': TrendingUp,
  twitter: Twitter,
  uncheck: CircleX,
  user: CircleUser,
  warning: TriangleAlert,
  ...CUSTOM_ICONS,     // CoreSync domain icons (I-09.11)
  // Value catalogue categories (I-09.12; mapping in src/icons/categories.js)
  'category-relationships': HeartHandshake,
  'category-health': Activity,
  'category-growth': Sprout,
  'category-career': Briefcase,
  'category-finance': Coins,
  'category-community': Users,
  'category-spirit': Sparkles,
  'category-fun': PartyPopper,
  'category-other': Tag,
};

/**
 * SVG icon. Decorative (aria-hidden) by default; pass `label` for a meaningful icon (role=img + <title>).
 * When the caller makes the icon itself interactive (e.g. `clickable()` gives role/aria-label), it stays exposed.
 * `filled` paints the shape with currentColor, for the solid look of the old `-fill` glyphs.
 */
export default function Icon({ name, label, size = '1em', filled = false, className = '', ...rest }) {
  const custom = name in CUSTOM_ICONS;
  const Component = ICONS[name];
  if (!Component) throw new Error(`Unknown icon "${name}"`);
  const classes = `cs-icon cs-icon-${name}${className ? ` ${className}` : ''}`;
  const a11y = {};
  if (label) {
    a11y.role = 'img';
    a11y['aria-label'] = label;
  } else if (!rest.role && !rest['aria-label']) {
    a11y['aria-hidden'] = 'true';
  }
  return (
    <Component
      size={size}
      className={classes}
      fill={filled ? 'currentColor' : 'none'}
      {...(custom ? { strokeWidth: CUSTOM_STROKE_WIDTH } : {})}
      focusable="false"
      {...a11y}
      {...rest}
    >
      {label ? <title>{label}</title> : null}
    </Component>
  );
}
