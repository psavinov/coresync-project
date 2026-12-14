# 19 · Admin (staff)

The only staff page in the app is the KPI dashboard. Role and plan management, flags and jobs are done through the
admin API (API docs at http://localhost:8000/api/v1/docs, "Authorize" with the Admin account's token).

Local user IDs (for admin API calls):

| Account | User ID |
|---------|---------|
| admin@coresync.me | d8e486d5-3170-45da-a9d2-bd559f5ead3c |
| free@coresync.me | 07a59c87-45c5-4891-aa34-aa9e25cd29e4 |
| advanced@coresync.me | a3da16e9-41cd-4307-929c-44440266f40a |
| premium@coresync.me | 72aa92d8-8817-4e1e-aa73-c69a66aa9823 |

### ADM-001 · Staff link in Settings
- User: Admin
- Steps: 1. Open Settings.
- Expected: A "KPI dashboard (staff)" link. Free/Advanced/Premium don't see it.

### ADM-002 · Two-step reminder for staff
- User: Admin (two-step off)
- Steps: 1. Log in.
- Expected: A banner asks staff to turn on two-step verification, with "Turn it on" opening the setup (ACC-010). It
  disappears once two-step is on.

### ADM-003 · KPI dashboard
- User: Admin
- Steps: 1. Open `/admin/kpis` (or the staff link).
- Expected: "KPI dashboard" with charts: North star (users following through, 7 days), Active users (Daily, Weekly,
  Monthly), Sign-ups, Activation within 24 h, Retention by sign-up day (Day 1/7/30), Follow-through rate, NPS, AI
  drafts. Each chart has "Latest: …" and "Show the numbers".

### ADM-004 · Change the period
- User: Admin
- Steps: 1. Period: "Last 7 days", then "Last 90 days".
- Expected: Charts redraw for the chosen period; today's point is marked "(so far)".

### ADM-005 · Download CSV
- User: Admin
- Steps: 1. "Download CSV".
- Expected: A CSV with one row per day and one column per series.

### ADM-006 · No data yet
- User: Admin on a fresh database
- Steps: 1. Open the dashboard.
- Expected: "No metrics for this period yet." — no broken charts.

### ADM-007 · Non-staff can't open it
- User: Free
- Steps: 1. Open `/admin/kpis`.
- Expected: "This page is for admins only." No numbers are shown.

### ADM-008 · Admin API refused for non-staff
- User: Free
- Steps: 1. In the API docs, authorize with Free's token and call `GET /api/v1/admin/roles`.
- Expected: 403 Forbidden.

### ADM-010 · Give a user a plan
- User: Admin
- Steps: 1. `POST /api/v1/admin/users/<Free's ID>/roles` with `{"role": "advanced"}`. 2. Later `DELETE
  /api/v1/admin/users/<Free's ID>/roles/advanced`.
- Expected: Free gets Advanced features at once and "Your plan changed to Advanced" in the inbox (NOT-009); after the
  delete Free is back on Free. Both changes appear in `GET /api/v1/admin/audit`.

### ADM-011 · The last admin can't be removed
- User: Admin (the only admin)
- Steps: 1. `DELETE /api/v1/admin/users/<Admin's ID>/roles/admin`.
- Expected: Refused with a message that the last admin can't be removed.

### ADM-012 · Log a user out everywhere
- User: Admin; Free logged in elsewhere
- Steps: 1. `DELETE /api/v1/admin/users/<Free's ID>/sessions`.
- Expected: Free is logged out at the next action in every browser.

### ADM-013 · Change a plan's limit
- User: Admin
- Steps: 1. `PATCH /api/v1/admin/roles/free/features` with `{"values.max": {"limit": 5}}`. 2. As Free, try to add a 6th
  value. 3. Set it back to 10.
- Expected: The new limit applies within a minute without anyone logging out; the change is in the audit log.

### ADM-014 · AI kill switch
- User: Admin
- Steps: 1. `PATCH /api/v1/admin/flags/ai_kill_switch` with `{"enabled": true}`. 2. As Premium, try "Improve with AI".
  3. Turn it off again.
- Expected: AI buttons disappear / AI requests are refused while it's on; everything else works. Back to normal after.

### ADM-015 · Community moderation
- User: Admin
- Before you start: COM-026 sent a report.
- Steps: 1. In the API docs open the moderation endpoints and list open reports. 2. Resolve the report.
- Expected: The report is listed with reason and note; resolving it changes its status and is audited.

### ADM-016 · Support tickets
- User: Admin
- Before you start: FB-002 and FB-003 sent tickets.
- Steps: 1. List support tickets in the admin API.
- Expected: Both tickets with their type, text, screenshot (bug) and reference number.

### ADM-017 · A/B experiment: create, start, results
- User: Admin
- Before you start: a variant flag (e.g. `onboarding_layout` with arms `a` and `b`, rollout 100 %, enabled)
- Steps: 1. `POST /api/v1/admin/experiments` with `_id`, `flag`, `control: "a"`, `metric: "onboarding_completed"`,
  `baseline: 0.3`, `mde: 0.1`. 2. `POST …/<id>/start`. 3. As a user, `POST /api/v1/me/experiments/<id>/exposure`.
  4. `GET …/<id>/results`.
- Expected: Created as a draft; start fixes the minimum sample per arm; the user gets arm `a` or `b`; results list
  both arms and say "collecting" until each arm has its minimum sample.

### ADM-018 · A running experiment can't be redesigned
- User: Admin, as ADM-017 after start
- Steps: 1. `PATCH …/<id>` changing `metric`. 2. `DELETE …/<id>`.
- Expected: Both refused (409 "locked" / only drafts can be deleted). Stopping it works.
