# 01 · Public pages

Pages anyone can open without logging in. Use a **private/incognito window** (nobody logged in) unless a case says
otherwise.

### PUB-001 · Landing page loads
- User: nobody (logged out)
- Steps: 1. Open the app's home page.
- Expected: The page shows "Welcome to CoreSync", the subtitle "Set goals that match what matters to you, and follow
  through.", an orange "Get started" button and a "Log in" button next to it. No error messages, no blank areas.
  On a phone (375 px wide) both buttons are visible without scrolling.

### PUB-002 · "Get started" opens sign-up
- User: nobody
- Steps: 1. On the home page click "Get started".
- Expected: The "Create your account" dialog opens.

### PUB-003 · Header "About" scrolls to the About section
- User: nobody
- Steps: 1. On the home page click "About" in the header.
- Expected: The page scrolls smoothly to "Live by what matters most". "About" looks selected in the header.

### PUB-004 · Header "Contact" scrolls to the Contact section
- User: nobody
- Steps: 1. Click "Contact" in the header.
- Expected: The page scrolls to "Contact" with the intro "Questions, ideas or feedback? Get in touch!", two small cards
  (the address, and the email address as a link that opens your mail app) and social icons (X, Facebook, Instagram,
  LinkedIn).

### PUB-005 · "Home" returns to the top
- User: nobody
- Steps: 1. Scroll to the bottom. 2. Click "Home" in the header.
- Expected: The page scrolls back to the top.

### PUB-006 · Header links work from other pages
- User: nobody
- Steps: 1. Open the Help center (footer › Help). 2. Click "About" in the header.
- Expected: The landing page opens and scrolls to "Live by what matters most".

### PUB-007 · Google Maps is not loaded without consent
- User: nobody
- Before you start: In the cookie banner choose "Reject all".
- Steps: 1. Go to the Contact section.
- Expected: No map is shown. Instead a note explains that loading the map sends your IP address to Google, with a
  "Load the map" button and an "Open in Google Maps" link.

### PUB-008 · Loading the map on request
- User: nobody
- Steps: 1. In Contact click "Load the map".
- Expected: The Google map appears. Reload the page: the map loads straight away (your choice was remembered as
  "External media" consent).

### PUB-009 · Footer links
- User: nobody
- Steps: 1. Scroll to the footer. 2. Open each link in turn: Help, What's new, Accessibility, Security, Privacy
  policy, Terms of service, Cookie notice.
- Expected: Each opens the right page with a heading that matches the link. The footer shows "© <current year>
  CoreSync".

### PUB-010 · Cookie banner appears on the first visit
- User: nobody (new private window)
- Steps: 1. Open the home page.
- Expected: A card at the bottom says "Cookies and similar storage" with "Reject all", "Accept all" and "Choose"
  buttons of equal weight, and a "Cookie notice" link. The rest of the page still works while it is open.

### PUB-011 · "Reject all" keeps every optional category off
- User: nobody
- Steps: 1. Click "Reject all". 2. Footer › "Cookie settings".
- Expected: The banner closes after step 1. In step 2 the cookie choices open as a dialog on top of the page with
  "Statistics" and "External media" switched off; "Strictly necessary" is on and can't be changed.

### PUB-012 · "Choose" lets you pick categories
- User: nobody
- Steps: 1. In a new private window click "Choose" on the banner. 2. Switch on "External media" only. 3. "Save choice".
- Expected: The banner closes. Reopening Cookie settings shows External media on, Statistics off.

### PUB-013 · Cookie settings dialog can be closed with Escape
- User: nobody
- Steps: 1. Footer › Cookie settings. 2. Press Escape.
- Expected: The dialog closes without changing your choice. Keyboard focus returns to the "Cookie settings" link.

### PUB-014 · Banner never covers dialog buttons
- User: nobody (new private window, banner still showing)
- Steps: 1. Click "Log in" in the header.
- Expected: The login dialog is fully usable: its "Log in" button and fields are not covered by the cookie banner.

### PUB-015 · Privacy policy, Terms, Cookie notice show a version
- User: nobody
- Steps: 1. Open Privacy policy, Terms of service and Cookie notice from the footer.
- Expected: Each page shows its text and a "Version …" line. Switching the app language (PUB-021) shows the page in
  that language.

### PUB-016 · Accessibility statement
- User: nobody
- Steps: 1. Footer › Accessibility.
- Expected: "Accessibility statement" with a "Last reviewed" date and the sections "Our commitment", "What we do",
  "Known limitations", "Tell us about a problem" with a contact email.

### PUB-017 · Help center home
- User: nobody
- Steps: 1. Footer › Help.
- Expected: The Help center lists topics, including Values, Goals, Targets, Actions, the report score, Plans, FAQ and
  Community safety.

### PUB-018 · Help article opens
- User: nobody
- Steps: 1. In the Help center open "Plans". 2. Use the breadcrumb "Help center" to go back.
- Expected: The article explains the Free, Advanced and Premium plans. The breadcrumb returns to the Help center home.

### PUB-019 · What's new page
- User: nobody
- Steps: 1. Footer › What's new.
- Expected: A list of recent changes, newest first, each with a date.

### PUB-020 · Unknown address shows "Page not found"
- User: nobody
- Steps: 1. Open `<app address>/this-does-not-exist`.
- Expected: "Page not found" with a "Go to the home page" link that works.

### PUB-021 · Language switcher on public pages
- User: nobody
- Steps: 1. Use the language selector in the header and pick Русский, then Español, then English.
- Expected: All visible texts change language each time (header, hero, footer). No raw keys such as
  `landing.hero.title` are visible anywhere.

### PUB-022 · Theme switcher on public pages
- User: nobody
- Steps: 1. Use the theme control in the header: Light, Dark, System.
- Expected: Colours change at once. Text stays readable in both themes. "System" follows the device setting.

### PUB-023 · Signed-in visitor sees "Keep improving"
- User: Free
- Steps: 1. Log in. 2. Open the home page address directly.
- Expected: The hero button reads "Keep improving" and opens the app.

### PUB-024 · App pages require login
- User: nobody
- Steps: 1. Open `<app address>/app/values` directly.
- Expected: You are sent to the home page and the "Log in to CoreSync" dialog opens.

### PUB-025 · Email link "/?login=1" opens the login dialog
- User: nobody
- Steps: 1. Open `<app address>/?login=1`.
- Expected: The login dialog opens and the address bar shows just the home address (no `?login=1`).

### PUB-026 · Header "Pricing" scrolls to the Pricing section
- User: nobody
- Steps: 1. On the home page look at the header links. 2. Click "Pricing".
- Expected: The header shows Home, About, Pricing, Contact in that order. The page scrolls to "Pricing", which sits
  between "Live by what matters most" and "Contact". "Pricing" looks selected in the header.

### PUB-027 · Pricing shows three plan cards with monthly prices
- User: nobody
- Steps: 1. Scroll to the Pricing section.
- Expected: Three cards side by side on a computer (stacked on a phone), each with a light shadow: **Free €0 / month**,
  **Advanced €2.99 / month**, **Premium €7.99 / month** (in $ for a browser set to English (United States)). Each card has a one-line summary and a short list of what the
  plan includes. During the beta the Advanced and Premium cards have a dashed blue border and "Coming soon!" at the
  bottom; Free doesn't. Below the cards: "Prices include VAT where it applies." and a link to compare plans.

### PUB-028 · Plan cards match what each plan really includes
- User: nobody, then free@, advanced@ and premium@coresync.me
- Steps: 1. Read each card's list. 2. Compare with "Plans and limits" in the README and with what each test user can do.
- Expected: Free: up to 10 values, check-ins and reminders, report with 30 days of history, goal and action ideas,
  community and chat, 3 AI drafts a day. Advanced: 25 values, a year of history, automatic weekly report and
  comparisons, 50 contacts and 10 invites a week, 10 AI drafts a day. Premium: unlimited values and history, AI coach
  (30 drafts a day), unlimited contacts and 30 invites a week, webhooks. Nothing on a card is missing from the plan.

### PUB-029 · Pricing in Spanish and Russian, light and dark
- User: nobody
- Steps: 1. Switch the language to Español, then to Русский. 2. Switch the theme to dark.
- Expected: The header link and title read "Precios" (Spanish) and "Тарифы" (Russian). Prices are formatted for the
  language ("2,99 €" in both) with "/ mes" or "/ месяц". All text is translated. Cards and text stay readable in
  dark mode.

### PUB-030 · Hero "Log in" opens the login dialog
- User: nobody
- Steps: 1. On the home page click "Log in" under the headline (not the one in the header).
- Expected: The "Log in to CoreSync" dialog opens.

### PUB-031 · "How it works" in three steps
- User: nobody
- Steps: 1. Scroll to "Live by what matters most".
- Expected: A one-line pitch, then three numbered steps with icons: "1. Name your values", "2. Set goals that serve
  them", "3. Act a little every day", and below them "See where your effort goes" (your report shows whether your time matches your values) with a
  report icon. Beside the
  steps (below them on a phone) a small drawing of a dot with orbits. Same in the dark theme, nothing cut off at
  375 px.

### PUB-032 · Top bar over the hero photo, light and dark
- User: Visitor
- Steps: 1. Open the landing page in the light theme, then in the dark theme. 2. Scroll down past the photo.
- Expected: Over the photo the top bar has no solid band in either theme: dark text on a soft light fade in light,
  white text in dark; the photo shows behind it, with no line at its edge. Past the photo it becomes a solid bar
  again (B-095).

### PUB-033 · Footer: open-source licences and version
- User: Visitor
- Steps: 1. Scroll to the footer. 2. Click "Open-source licences".
- Expected: The list of third-party software opens (`/third-party-notices.txt`, "CoreSync: third-party software",
  with each package's licence). On a release build the copyright line ends with "· version <release>"; in
  es/ru the link reads "Licencias de código abierto" / "Лицензии открытого ПО".
