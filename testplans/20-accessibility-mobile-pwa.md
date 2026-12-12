# 20 · Accessibility, mobile and installable app

### A11Y-001 · Skip link
- User: Free
- Steps: 1. Load any page. 2. Press Tab once.
- Expected: "Skip to content" appears; Enter moves focus to the main content.

### A11Y-002 · Whole app by keyboard
- User: Free
- Steps: 1. Without a mouse: add a value, add a goal, add an action, check it in, open Settings, log out.
- Expected: Everything is reachable with Tab / Shift+Tab / Enter / Space / arrows / Escape. Focus is always visible.

### A11Y-003 · Dialogs trap and return focus
- User: Free
- Steps: 1. Open each dialog/editor (value, goal, action, settings, feedback, cookie settings). 2. Tab around. 3. Escape.
- Expected: Focus starts in the main field, stays inside while open, and returns to the button that opened it.

### A11Y-004 · Form errors
- User: Free
- Steps: 1. Submit the goal editor empty.
- Expected: An error summary at the top ("Please fix this problem:") linked to the field; the field shows the error
  next to it; focus moves to the summary or the first field with a problem.

### A11Y-005 · Screen reader basics
- User: Free with VoiceOver (Mac) or NVDA (Windows)
- Steps: 1. Navigate Today, Values and Report by headings and landmarks. 2. Check in an action.
- Expected: Each page has one main heading; buttons have clear names (e.g. "Mark <action> done"); confirmations are
  announced.

### A11Y-006 · Zoom to 400 %
- User: Free
- Steps: 1. Zoom the browser to 400 %.
- Expected: Everything still works in one column; no text cut off; no horizontal scrolling except the map.

### A11Y-007 · Contrast in both themes
- User: Free
- Steps: 1. Check text, links and buttons in Light and Dark.
- Expected: All text is easy to read; links are recognisable without relying on colour alone (underline or similar).

### A11Y-008 · Automated check
- User: Free
- Steps: 1. Run the axe DevTools browser extension on Today, Values, a goal page, Report, Settings, Community.
- Expected: No serious or critical issues.

### MOB-001 · Phone layout
- User: Free in a 390 × 844 window (or a phone)
- Steps: 1. Visit Today, Values, a goal, Report, Settings, Community.
- Expected: A bottom tab bar (Today, Values, Report, Community…) replaces the sidebar; nothing overlaps; dialogs fill
  the screen with the main button always visible.

### MOB-002 · Floating "+" button
- User: Free on a phone-sized window
- Steps: 1. On Values tap "+". 2. On a value's goals tap "+". 3. On a goal page tap "+".
- Expected: The button reads "Add value", "Add goal", "Add sub-goal" and opens the matching editor. It isn't shown on
  other pages.

### MOB-003 · Header menu on phones
- User: nobody, phone-sized window
- Steps: 1. Tap "Open menu". 2. Tap "About".
- Expected: The menu opens, the page scrolls to About, and the menu closes ("Close menu").

### PWA-001 · Install the app
- User: Free in Chrome or Edge (desktop or Android)
- Steps: 1. When "Install CoreSync" appears tap "Install" (or use the browser's install icon).
- Expected: CoreSync opens in its own window with its icon; "Not now" hides the prompt.

### PWA-002 · Offline banner
- User: Free
- Steps: 1. Go offline (DevTools › Network › Offline).
- Expected: A banner says you're offline; pages already visited still show; check-ins are saved on the device (TOD-013).

### PWA-003 · New version
- User: Free
- Before you start: The developer deploys a new frontend build.
- Steps: 1. Keep the app open; return to it later.
- Expected: The app switches to the new version at a quiet moment without losing typed data.
