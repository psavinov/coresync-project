# Test-plan tests

One Playwright file per test plan or group of plans; the number in the name is the number of the plan in [`testplans/`](../../README.md).
How to run them, and the helpers: [`testplans/specs/`](../README.md).

| File | Covers |
|------|--------|
| [`01-public.spec.mjs`](01-public.spec.mjs), [`02-signup.spec.mjs`](02-signup.spec.mjs), [`03-login.spec.mjs`](03-login.spec.mjs) | Public pages, sign-up, login |
| [`04-07-core.spec.mjs`](04-07-core.spec.mjs), [`05-today-catch-up.spec.mjs`](05-today-catch-up.spec.mjs), [`07-34-goal-measure.spec.mjs`](07-34-goal-measure.spec.mjs) | Onboarding, Today, values, goals |
| [`05-16-coach.spec.mjs`](05-16-coach.spec.mjs), [`05-17-skip-reason.spec.mjs`](05-17-skip-reason.spec.mjs), [`05-18-quick-add.spec.mjs`](05-18-quick-add.spec.mjs), [`07-31-ai-semantic.spec.mjs`](07-31-ai-semantic.spec.mjs) | AI coach |
| [`08-10.spec.mjs`](08-10.spec.mjs) | Actions and reminders, map, report |
| [`11-14-settings.spec.mjs`](11-14-settings.spec.mjs) | Settings |
| [`15-community.spec.mjs`](15-community.spec.mjs) | Community |
| [`16-17.spec.mjs`](16-17.spec.mjs) | Notifications, help and feedback |
| [`18-19.spec.mjs`](18-19.spec.mjs) | Plans and limits, staff tools |
| [`20-21.spec.mjs`](20-21.spec.mjs) | Accessibility, mobile, security and privacy |
| [`22-24.spec.mjs`](22-24.spec.mjs) | Time zones, errors, native-app API |
| [`25-billing.spec.mjs`](25-billing.spec.mjs) | Billing |

A title starts with the case ids it covers, for example `COM-006`. When a test finds a bug, file it in [`plans/Bugs/`](../../../plans/Bugs/README.md).
