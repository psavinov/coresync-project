# 14 · Settings › Language and Appearance

### LNG-001 · Change the app language
- User: Free
- Steps: 1. Settings › Language › pick Русский.
- Expected: The whole app switches to Russian at once, with no reload. No raw keys (like `settings.title`) anywhere.

### LNG-002 · Language follows you to another device
- User: Free
- Steps: 1. Set Español (LNG-001). 2. Log in as Free in another browser.
- Expected: The app opens in Spanish.

### LNG-003 · Emails in your language
- User: a new account set to Русский
- Steps: 1. Trigger any email (e.g. "Forgot your password?").
- Expected: The email is in Russian, including dates with Russian month names.

### LNG-004 · Dates and numbers per language
- User: Free
- Steps: 1. Switch between English, Русский and Español and look at the report and goal deadlines.
- Expected: Dates and numbers follow the language's format.

### LNG-005 · Every screen is translated
- User: Free
- Steps: 1. In Русский, then Español, visit every page in 05–17 at least once.
- Expected: No English left over (except names you typed), no raw keys, nothing cut off or overlapping.

### APP-001 · Theme
- User: Free
- Steps: 1. Settings › Appearance › Light, Dark, System.
- Expected: Colours change at once; "System follows your device's light or dark setting." Text and buttons stay
  readable in both themes. The choice is kept after reload.

### APP-002 · Theme in the header
- User: Free
- Steps: 1. Use the header theme control.
- Expected: Same effect as APP-001 and the Settings tab shows the same choice.

### APP-003 · Reduce motion
- User: Free
- Steps: 1. Turn on "Reduce motion". 2. Open dialogs, menus, the map; use "About" on the landing page.
- Expected: No animations or smooth scrolling. The setting is per device (another browser keeps animations).

### APP-004 · Device reduced-motion setting
- User: Free with "Reduce motion" off, the OS set to reduce motion
- Steps: 1. Open the app.
- Expected: Animations are off, following the device.
