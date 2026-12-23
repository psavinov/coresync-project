# 18 · Plans and limits

One case per limit, run with the account named. The full table is in the README. When a limit blocks you, the app must
explain it in plain words and link to "See what each plan includes" — never a dead button or a generic error.

### PLN-001 · Plans help article
- User: nobody
- Steps: 1. Help center › Plans.
- Expected: Free and Premium ($7.99) with what each includes, matching the README table; no Premium, no webhooks.

### PLN-002 · Upgrade prompt wording
- User: Free
- Steps: 1. Find any locked feature (Compare reports, Suggested actions, Chat).
- Expected: "<Feature>: available on Premium." During the beta (paid plans not on sale) a "See what each plan
  includes" link, no upgrade button; once on sale, an "Upgrade to Premium" button instead (BIL-018). The link opens the Plans article
  in a new tab.

### PLN-003 · Values limit (Free 10 / Premium none)
- Users: Free, Premium
- Steps: See VAL-020, VAL-022.
- Expected: As described there.

### PLN-004 · Saved reports (Free 4 within 30 days)
- User: Free
- Steps: See REP-031.
- Expected: As described there; Premium keeps all.

### PLN-005 · Compare reports (Premium)
- Users: Free, Premium
- Steps: See REP-032, REP-034.

### PLN-006 · Automatic weekly report (Premium)
- Users: Free, Premium
- Steps: See REP-035.
- Expected: Only Premium gets it.

### PLN-007 · Suggested actions (every plan)
- Users: Free, Premium
- Steps: See ACT-017, ACT-020.

### PLN-008 · Goal ideas shown (Free 5)
- Users: Free, Premium
- Steps: 1. Open "Need inspiration?" for the same value with each account.
- Expected: Free sees at most 5 ideas; Premium can see more with "Show more".

### PLN-009 · Suggestion requests per day (Free 50)
- User: Free
- Steps: 1. Open and close "Need inspiration?" / action ideas more than 50 times in a day (or ask the developer to lower
  the limit for the test).
- Expected: After the limit: "Suggestion requests per day: you've used all 50 for now. More from <time>."

### PLN-010 · AI drafts per day (Free 3 / Premium 30)
- Users: Free, Premium (AI on)
- Steps: See GOAL-025, GOAL-026; for Premium repeat 31 times.
- Expected: Free stops after 3; Premium after 30.

### PLN-011 · AI goal ideas (Premium)
- Users: Free, Premium
- Steps: See GOAL-022.
- Expected: Only Premium gets the "AI goal ideas" list.

### PLN-012 · Chat (every plan)
- Users: Free, Premium
- Steps: See COM-020, COM-025.

### PLN-013 · Invites per week (Free 1 / Premium 30)
- Users: both
- Steps: See COM-010.

### PLN-014 · Contacts (Free 3 / Premium none)
- User: Free
- Steps: See COM-019.

### PLN-015 · People-like-you pages per day (3 / 10)
- Users: both
- Steps: See COM-004.

### PLN-016 · Plan change applies at once
- User: Free
- Steps: 1. While Free is logged in, an admin gives Free the Premium plan (ADM-010). 2. In Free's browser open Report.
- Expected: Within a minute, "Compare reports" is available without logging out; the inbox says "Your plan changed to
  Premium". Revert afterwards.

### PLN-017 · Downgrade keeps data
- User: Premium with 15 values (temporarily)
- Steps: 1. Admin moves Premium to Free. 2. Open Values.
- Expected: All 15 values are still there and editable; only adding an 11th+ is blocked. Revert afterwards.

### PLN-018 · Webhooks (Premium, API only)
- User: Premium
- Steps: 1. Using the API docs, create a webhook subscription with Premium's token; then try with Free's.
- Expected: Premium succeeds; Free gets "Webhooks: available on Premium." (403).

### PLN-019 · AI coaching on Today (Premium)
- Users: Free, Premium (AI on, each seeded with `scripts.seed_coaching_demo`, see 05-today)
- Steps: 1. Open Today as each. 2. As Free, call `GET /api/v1/users/<id>/ai/reschedule` (DevTools or API docs).
- Expected: Premium sees the Coach card (TOD-019); Free doesn't, and the call answers 403
  `FEATURE_NOT_AVAILABLE` ("AI coaching on Today: available on Premium."). Coaching drafts don't use the daily AI
  drafts of PLN-010.

### PLN-020 · Nobody loses a feature when Advanced is retired
- User: an account that had Advanced (developer: a database from before migration 0073, or Premium B on the local stack)
- Steps: 1. Run the migrations. 2. Log in; open Settings › Subscription, Values and Report. 3. Open `/pricing?plan=advanced`.
- Expected: The plan is Premium, with everything Advanced had (compare reports, weekly report, history) and no value limit.
  A subscription still shows its old price ("€2.99 a month"). The link opens the plans page with Free and Premium only.
