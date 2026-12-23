# CoreSync test plans

Manual test plans for every feature of CoreSync, written for testers who don't read code. Each file covers one area;
each case checks **one** thing.

## Where to test

| What | Where (local stack) |
|------|---------------------|
| The app | http://localhost:8080 (Docker `web` service), or http://localhost:3000 when the dev server runs (`npm start`) |
| Emails (verification, reset, reminders, digests) | Mailpit: http://localhost:8025 — every email the app sends lands here |
| API docs (admin cases only) | http://localhost:8000/api/v1/docs |

## Test accounts

Passwords are kept outside these documents — ask the test lead.

| Account | Plan / role | Use it for |
|---------|-------------|------------|
| **free@coresync.me** ("Free") | Free plan | Everything a new, non-paying user can do; limits and upgrade prompts |
| **premium@coresync.me** ("Premium") | Premium plan ($7.99 a month) | Everything, no value limit, 30 AI drafts a day, AI goal ideas |
| **advanced@coresync.me** ("Premium B") | Premium plan (it had Advanced until that plan was retired, I-07.15) | A second Premium user: community, contacts, chat, access checks |
| **admin@coresync.me** ("Admin") | Admin (staff) + Free plan | KPI dashboard, staff-only pages and checks |
| **A new account** | Free plan | Sign-up, email verification, onboarding: create it during the test (use a fresh address such as `tester+<date>@example.com`; all mail goes to Mailpit) |

The four fixed accounts are already email-verified and older than 7 days, so community features are available to
them. When a case says "a new account", sign up a fresh one.

**Need more accounts, or accounts with data already in them?** [test-users/](test-users/README.md) creates as many as
you want in the local stack, on Free or Premium.

## Before the first test run: give each fixed account some data

The fixed accounts start empty, so their first login opens the setup wizard. Once per account (Free, Premium,
Premium B, Admin):

1. Log in and complete the wizard (04-onboarding): pick **3–5 values**, a goal for each, and 2–3 first steps.
2. On one goal, fill all three targets (Minimum, Target, Stretch) and set a deadline 2 weeks ahead.
3. Add one repeating daily action and check it in on Today.
4. Finish one weekly review (10-report-and-review, REP-020 – REP-024) so a saved report exists.

Cases marked "Before you start: account has data" assume this was done.

## Plan limits at a glance

| Feature | Free | Premium |
|---------|------|---------|
| Values | up to 10 | unlimited |
| Saved reports kept | 4, last 30 days | unlimited |
| Compare two reports | no | yes |
| Automatic weekly report | no | yes |
| Suggested actions on a goal | yes | yes |
| Goal ideas per request | 5 | unlimited |
| Suggestion requests per day | 50 | 1000 |
| AI drafts per day ("Improve with AI", "Explain") | 3 | 30 |
| AI goal ideas; webhooks (API only, not on the plan lists) | no | yes |
| AI coaching on Today (best times, at-risk actions, reflection) | no | yes |
| Quick add from a sentence (Today; no AI opt-in) | yes | yes |
| Community: see people / invite | yes | yes |
| Community: chat with contacts | yes | yes |
| Invites per week | 1 | 30 |
| Contacts | up to 3 | unlimited |
| "People like you" pages per day | 3 | 10 |

**Beta (BILLING_ENABLED off, the default):** paid plans can't be bought. Prices and plans are still shown, with a
dashed border and "Coming soon!"; there is no upgrade button anywhere (plan 25, section J). The Premium test accounts get their plan from an admin.

## How to read a case

```
### VAL-003 · Short title of the one thing being checked
- User: which account
- Before you start: what must already be true
- Steps: numbered actions
- Expected: what you should see; anything else is a bug
```

- "Pass" only if **every** line under *Expected* is true.
- Note the browser, screen size, language and account in every bug report. Use **Help & feedback › Report a bug**
  in the app (see `17-help-feedback-surveys.md`) or the team tracker.
- Unless a case says otherwise, use a desktop browser window at least 1280 px wide, English, light theme.

## Files

| File | Area |
|------|------|
| [01-public-pages.md](01-public-pages.md) | Landing page (incl. Pricing), header/footer, legal pages, cookies, help center, what's new, 404 |
| [02-sign-up-and-verification.md](02-sign-up-and-verification.md) | Sign-up with email or Google, bot check, email verification |
| [03-log-in-and-sessions.md](03-log-in-and-sessions.md) | Log in/out, forgot/reset password, two-step login, passkey login, re-consent |
| [04-onboarding.md](04-onboarding.md) | First-run setup wizard |
| [05-today.md](05-today.md) | Today page: check-ins, streak, next steps, offline check-ins |
| [06-values.md](06-values.md) | Values grid, catalogue, custom values, colours, order, sidebar |
| [07-goals.md](07-goals.md) | Goal tree, goal editor, targets, deadlines, sub-goals, inspiration, AI goal drafts |
| [08-actions-and-reminders.md](08-actions-and-reminders.md) | Actions, repeats, suggested actions, targets ladder, reminders |
| [09-map.md](09-map.md) | Map of values and goals |
| [10-report-and-review.md](10-report-and-review.md) | Report, explanations, PDF, weekly review, history, compare, AI weekly recap |
| [11-settings-profile.md](11-settings-profile.md) | Settings › Profile: name, email change, date of birth, news, picture |
| [12-settings-social-privacy.md](12-settings-social-privacy.md) | Settings › Social & privacy: community card, bio, city, consents, AI opt-in |
| [13-settings-account-security.md](13-settings-account-security.md) | Settings › Account: password, two-step, passkeys, sessions, calendar link, import, export, delete |
| [14-settings-language-appearance.md](14-settings-language-appearance.md) | Language, theme, reduce motion |
| [15-community.md](15-community.md) | People like you, invites, contacts, chat, report and block |
| [16-notifications.md](16-notifications.md) | Bell inbox, live toasts, emails |
| [17-help-feedback-surveys.md](17-help-feedback-surveys.md) | Feedback/bug/feature dialog, NPS and review surveys |
| [18-plans-and-limits.md](18-plans-and-limits.md) | What each plan allows, upgrade prompts |
| [19-admin.md](19-admin.md) | Staff-only pages and admin checks |
| [20-accessibility-mobile-pwa.md](20-accessibility-mobile-pwa.md) | Keyboard, screen reader basics, mobile layout, install, offline |
| [21-security-privacy.md](21-security-privacy.md) | Cross-cutting security and privacy checks |
| [22-time-zones-and-dates.md](22-time-zones-and-dates.md) | Local day, account time zone, reminder times, late check-ins, date formats |
| [23-errors-and-recovery.md](23-errors-and-recovery.md) | Server/network errors, edit conflicts, rate limits, deleted links, bouncing email |
| [24-native-app-api.md](24-native-app-api.md) | Token login/refresh for the iOS/Android apps, push device registry |
| [25-billing-and-subscriptions.md](25-billing-and-subscriptions.md) | Plans page, checkout, Stripe payment, Settings › Subscription, Manage billing, trial, renewals and failed payments, billing emails |
