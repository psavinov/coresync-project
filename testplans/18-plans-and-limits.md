# 18 · Plans and limits

One case per limit, run with the account named. The full table is in the README. When a limit blocks you, the app must
explain it in plain words and link to "See what each plan includes" — never a dead button or a generic error.

### PLN-001 · Plans help article
- User: nobody
- Steps: 1. Help center › Plans.
- Expected: Free, Advanced ($2.99) and Premium ($7.99) with what each includes, matching the README table.

### PLN-002 · Upgrade prompt wording
- User: Free
- Steps: 1. Find any locked feature (Compare reports, Suggested actions, Chat).
- Expected: "<Feature>: available on Advanced." During the beta (paid plans not on sale) a "See what each plan
  includes" link, no upgrade button; once on sale, an "Upgrade to Advanced" button instead (BIL-018). The link opens the Plans article
  in a new tab.

### PLN-003 · Values limit (Free 10 / Advanced 25 / Premium none)
- Users: Free, Advanced, Premium
- Steps: See VAL-020, VAL-021, VAL-022.
- Expected: As described there.

### PLN-004 · Saved reports (Free 4 within 30 days)
- User: Free
- Steps: See REP-031.
- Expected: As described there; Advanced keeps 52 within a year, Premium all.

### PLN-005 · Compare reports (Advanced+)
- Users: Free, Advanced
- Steps: See REP-032, REP-034.

### PLN-006 · Automatic weekly report (Advanced+)
- Users: Free, Advanced
- Steps: See REP-035.
- Expected: Only Advanced and Premium get it.

### PLN-007 · Suggested actions (every plan)
- Users: Free, Advanced
- Steps: See ACT-017, ACT-020.

### PLN-008 · Goal ideas shown (Free 5)
- Users: Free, Advanced
- Steps: 1. Open "Need inspiration?" for the same value with each account.
- Expected: Free sees at most 5 ideas; Advanced can see more with "Show more".

### PLN-009 · Suggestion requests per day (Free 50)
- User: Free
- Steps: 1. Open and close "Need inspiration?" / action ideas more than 50 times in a day (or ask the developer to lower
  the limit for the test).
- Expected: After the limit: "Suggestion requests per day: you've used all 50 for now. More from <time>."

### PLN-010 · AI drafts per day (Free 3 / Advanced 10 / Premium 30)
- Users: Free, Advanced, Premium (AI on)
- Steps: See GOAL-025, GOAL-026; for Advanced repeat 11 times, for Premium 31 times.
- Expected: Free stops after 3; Advanced after 10; Premium after 30.

### PLN-011 · AI goal ideas (Premium)
- Users: Advanced, Premium
- Steps: See GOAL-022.
- Expected: Only Premium gets the "AI goal ideas" list.

### PLN-012 · Chat (every plan)
- Users: Free, Advanced
- Steps: See COM-020, COM-025.

### PLN-013 · Invites per week (Free 1 / Advanced 10 / Premium 30)
- Users: all three
- Steps: See COM-010.

### PLN-014 · Contacts (Free 3 / Advanced 50 / Premium none)
- User: Free
- Steps: See COM-019.

### PLN-015 · People-like-you pages per day (3 / 5 / 10)
- Users: all three
- Steps: See COM-004.

### PLN-016 · Plan change applies at once
- User: Free
- Steps: 1. While Free is logged in, an admin gives Free the Advanced plan (ADM-010). 2. In Free's browser open Report.
- Expected: Within a minute, "Compare reports" is available without logging out; the inbox says "Your plan changed to
  Advanced". Revert afterwards.

### PLN-017 · Downgrade keeps data
- User: Advanced with 15 values (temporarily)
- Steps: 1. Admin moves Advanced to Free. 2. Open Values.
- Expected: All 15 values are still there and editable; only adding an 11th+ is blocked. Revert afterwards.

### PLN-018 · Webhooks (Premium, API only)
- User: Premium
- Steps: 1. Using the API docs, create a webhook subscription with Premium's token; then try with Advanced's.
- Expected: Premium succeeds; Advanced gets "Webhooks: available on Premium." (403).

### PLN-019 · AI coaching on Today (Advanced and Premium)
- Users: Free, Advanced, Premium (AI on, each seeded with `scripts.seed_coaching_demo`, see 05-today)
- Steps: 1. Open Today as each. 2. As Free, call `GET /api/v1/users/<id>/ai/reschedule` (DevTools or API docs).
- Expected: Advanced and Premium see the Coach card (TOD-019); Free doesn't, and the call answers 403
  `FEATURE_NOT_AVAILABLE` ("AI coaching on Today: available on Advanced."). Coaching drafts don't use the daily AI
  drafts of PLN-010.
