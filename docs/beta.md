# Private beta: how it runs

Decisions for the friends-and-family beta (Beta-Readiness BR-19, BR-17), recorded. They are the
recommended defaults; change them here first, then in the configuration.

## What testers get

| Area | Beta setting | Switch |
|------|--------------|--------|
| Plans | Everyone on **Free**. Prices and paid plans are shown, marked "Coming soon!"; nothing can be bought | `BILLING_ENABLED=false` (default) · [billing.md](billing.md) |
| Free plan | 10 values, 3 AI drafts a day, action and goal ideas, chat (when Community is on) | role matrix, migration 0060 |
| AI coach | On (in-house rules engine, no paid provider) | `AI_DISABLED=1` (env) or the `ai_kill_switch` flag |
| Community (Discover, invites, contacts, chat) | **Off in wave 1**: matching uses values (special-category data) and the DPIA (E-13.06) isn't signed off. **Frozen** (I-06.27): see "When Community comes back" | `social` rollout flag: SPA menu, route, matching settings **and** the API (`SOCIAL_OFF`) |
| Live updates, map, report history | On | `sse`, `canvas_map`, `report_v2` flags |
| Report simulator, weekly recap and focus | On for free and paid (RI-002) | `report_simulator`, `report_recap` flags; options in [analytics/feature-flags.md](analytics/feature-flags.md) |
| Sign-up | **Invite code required** | `SIGNUP_INVITE_CODES` |

Flags change at once (`PATCH /api/v1/admin/flags/<key>`, or the flags admin API); the SPA picks them up within 15 minutes or on
reload. Env switches need an API restart.

## Admission in waves

| Wave | Who | Size | Code (example) | Opens when |
|------|-----|-----:|----------------|-----------|
| 1 | Family and close friends | ≤ 20 | `FAMILY:20` | go decision (BR-23) |
| 2 | Friends of friends (Community only if its criteria below are met) | ≤ 50 | `FRIENDS:50` | wave 1 ran 2 weeks with no open Blocker, DPIA signed |
| 3 | Small public waitlist | ≤ 150 | `WAVE3:150` | wave 2 exit check (BR-20 metrics trending to target) |

* Set `SIGNUP_INVITE_CODES="FAMILY:20"` (comma-separated `CODE:LIMIT`, 4–40 letters, digits, `-`, `_`; case doesn't
  matter) and restart the API. Empty means open sign-up: don't ship that during the beta.
* Share the link `https://<domain>/?invite=FAMILY`: it opens Sign up with the code filled in. Typing it works too.
* Each code admits up to its limit; the count is in `signup_invites` (`{_id: code, used}`), and every account keeps
  the code it used (`users.invite_code`) so waves can be compared. Raise a limit by redeploying with a bigger
  number; remove a code to close it.
* Google sign-up goes through the same check.

## When Community comes back

Community (Discover, invites, contacts, chat) is **frozen** (I-06.27): the `social` flag is off on every
new database, and there is no new work on it beyond security fixes and what other changes need to keep its tests green.
The code, the data and the safety tools (blocking, reporting) stay.

It is turned on, first for the `beta` cohort, when **all** of these hold:

1. **DPIA signed** (E-13.06): matching uses values, which can reveal special-category data.
2. **People stay without it:** D7 retention ≥ 0.25 and D30 ≥ 0.15 for the pooled cohorts, the thresholds approved for the
   beta exit ([privacy/business-metrics.md](privacy/business-metrics.md) §9). Community can't fix a product people leave.
3. **Enough people to match:** at least 50 weekly active users, so "People like you" isn't empty.
4. **Testers ask for it:** at least 5 different testers name it in feedback or interviews.
5. **Moderation is staffed:** someone answers reports within one working day.

Decide at the wave 2 exit check. If 2 or 4 still fails at the end of wave 3, remove the module instead (a new ticket,
like the experiments module in I-14.18).

To turn it on: `PATCH /api/v1/admin/flags/social {"enabled": true, "rollout": 100}`; the cohort targeting is already set.

## Support and feedback

* **Mailbox:** `SUPPORT_EMAIL` (default `support@<EMAIL_FROM domain>`). Reply within **2 working days**; within **1
  working day** when the tester can't use the app.
* **In the app:** "Send feedback" (profile menu) creates a support ticket with the release, route and error id;
  staff answer through the support admin API ([runbooks/support-tickets.md](runbooks/support-tickets.md)).
* **Triage, every working day:** new tickets and error groups (`GET /api/v1/admin/errors`; new groups are also emailed to ops). A real defect becomes a bug
  (`plans/Bugs/B-NNN`), a readiness gap a `BI-NNN`; tell the tester when it's fixed (What's new).
* **Known issues:** listed at the top of the tester welcome email and in What's new until fixed.

## Data

* **No reset at the end of the beta.** Testers keep their values, goals and history into the public launch.
* Anyone can export (Settings › Account › "Download my data") or delete their account at any time.
* If a reset ever becomes necessary, testers get 30 days' notice by email with a reminder to export.
* This is stated in the beta terms (BR-16) and in the welcome email below.

## Welcome email (send with the invite link)

**English**

> Subject: You're invited to the CoreSync beta
>
> Hi {name},
>
> CoreSync helps you set goals that match what matters to you, and follow through. You're one of the first people to
> try it. Sign up here: {link} (your invite code: {code}).
>
> * It's free during the beta. Paid plans are shown but not on sale yet.
> * It's a beta: things may break. Use "Send feedback" in the app's profile menu, or reply to this email. We answer within two
>   working days.
> * Your data stays when the beta ends, and you can download or delete it any time in Settings.
> * Known issues right now: {known_issues}
>
> Thank you for helping!

**Español**

> Asunto: Te invitamos a la beta de CoreSync
>
> Hola, {name}:
>
> CoreSync te ayuda a fijar metas que encajan con lo que te importa y a cumplirlas. Eres de las primeras personas en
> probarlo. Regístrate aquí: {link} (tu código de invitación: {code}).
>
> * Es gratis durante la beta. Los planes de pago se muestran, pero aún no están a la venta.
> * Es una beta: puede fallar algo. Usa «Enviar comentarios» en el menú de perfil de la app o responde a este correo. Respondemos en
>   dos días laborables.
> * Tus datos se conservan cuando termine la beta, y puedes descargarlos o borrarlos cuando quieras en Ajustes.
> * Problemas conocidos ahora mismo: {known_issues}
>
> ¡Gracias por ayudarnos!

**Русский**

> Тема: Приглашение в бету CoreSync
>
> Здравствуйте, {name}!
>
> CoreSync помогает ставить цели, которые соответствуют вашим ценностям, и доводить их до конца. Вы одни из первых,
> кто его попробует. Зарегистрируйтесь по ссылке: {link} (код приглашения: {code}).
>
> * Во время беты всё бесплатно. Платные тарифы показаны, но пока не продаются.
> * Это бета: что-то может не работать. Пишите через «Оставить отзыв» в меню профиля или ответьте на это
>   письмо. Мы отвечаем в течение двух рабочих дней.
> * Ваши данные сохранятся после окончания беты; скачать или удалить их можно в любой момент в настройках.
> * Известные проблемы сейчас: {known_issues}
>
> Спасибо за помощь!
