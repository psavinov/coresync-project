# 11. Delivery channels plan: transactional email, Web Push, digests

**Status:** built; the production mail server and push with real browsers are pending · [tracker](Decomposition-internal/PROGRESS.md) · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why it's needed:** plans 2, 5, 6, 8 and 10 all say "send an email" or "Web Push later" (verification, password reset, reminders, invite and message digests, weekly report, dunning), but no plan owns the delivery layer. Plan 8 delivers **in-app** (SSE); this plan delivers **out-of-app**. Without it the core promise ("reminders that actually remind") and account recovery don't work.

## 11.1 Channel matrix

| Notification (plan 8 `type`) | In-app (SSE) | Web Push | Email | Default |
|------------------------------|--------------|----------|-------|---------|
| Email verification, password reset, email change confirmation, security alert (new login, password changed) | — | — | **always** (transactional, can't be disabled) | email |
| `reminder.due` | ✔ | ✔ | optional instant | in-app + push |
| Morning summary ("4 actions today") | ✔ | ✔ | optional | push |
| `invite.received`, `invite.accepted` | ✔ | ✔ | digest | in-app + push + daily digest |
| `message.received` | ✔ | ✔ (preview only if allowed) | digest | in-app + push |
| `report.ready` / weekly review | ✔ | ✔ | weekly email with the summary | in-app + weekly email |
| Billing (receipt, payment failed, trial ending) | ✔ | — | **always** | email |
| Product news | — | — | only with marketing consent (`subscribed_to_news`) | off |

User preferences (plan 8 §8.4 `notification-preferences`): per type × channel, quiet hours (in the user's timezone), and digest frequency.

## 11.2 Architecture

```
notify(user, type, …)  (plan 8)          → inbox + SSE
        └─► delivery router (job, plan 12) ─┬─ Web Push sender  (VAPID, pywebpush)
                                            ├─ Email sender     (provider API, templates)
                                            └─ Digest scheduler (aggregates undelivered items per user/day/week)
```
- The router decides channels from preferences, quiet hours, user presence (skip push/email if an SSE stream is active and the notification was read within 2 min) and rate caps (≤ 1 push per minute per user, collapse duplicates).
- Every delivery is **idempotent**: `deliveries {notification_id, channel, status, provider_id, attempts, last_error}`, retried with backoff and dead-lettered after N attempts.

## 11.3 Email

- **Sending (in-house, default):** a thin adapter interface (`EmailSender.send(template, to, lang, params)`) with an **SMTP backend** (`smtplib`), sending through our own mail server: **self-hosted Postfix + OpenDKIM** (container next to the worker) or, for low volume, the existing mailbox SMTP of the coresync.me domain. It's free, but needs careful DNS (SPF, DKIM, DMARC, reverse DNS/PTR on the sending IP), gradual IP warm-up and blocklist monitoring.
- **Last resort, only with the author's explicit consent:** a transactional email API (Postmark, Amazon SES, Azure Communication Services Email) if deliverability or volume requires it. The adapter makes that a configuration switch.
- **Domain setup:** `mail.coresync.me` with **SPF, DKIM, DMARC** (`p=quarantine` → `reject`), plus `List-Unsubscribe` and `List-Unsubscribe-Post` headers (Gmail/Yahoo bulk-sender rules), and a custom return-path.
- **Templates:** MJML → responsive HTML + plain-text versions, per language (en/ru/es from plan 1, using the user's `language`), light design (plan 9 brand), stored in `backend/templates/email/<name>/<lang>.mjml` and compiled in CI. Preview route in dev (`/dev/emails/<name>?lang=ru`).
- **Bounces and complaints (in-house):** VERP return-path addresses (`bounce+<token>@mail.coresync.me`) deliver bounce reports to a bounce mailbox. A job parses the DSNs and marks the address `undeliverable` (stop sending, show a banner in the app to fix the email). Spam complaints arrive through feedback loops (`abuse@`/`fbl@`) and mark `complained` (unsubscribe from everything non-transactional). With an external provider (consent only), its webhooks would feed the same handler.
- **Security emails:** verification and reset links use single-use, hashed tokens (`email_tokens` collection, TTL 24 h / 1 h), and never reveal whether an email exists ("If an account exists, we sent a link").
- **Unsubscribe:** one-click signed links per category (no login required), reflected in preferences.
- **Inbound mail (in-house):** a worker job reads the `support@` and bounce mailboxes over IMAP (or Postfix pipes them to the job), turning support emails into `support_tickets` (plan 14) and bounces into delivery status updates.

## 11.4 Web Push (PWA, plan 4)
- **VAPID** keys (in secrets), and a **service worker** (`sw.js`, Vite PWA plugin) handling `push` and `notificationclick` (deep link to the route from the payload).
- `push_subscriptions { user_id, endpoint, keys, ua, created_at, last_success_at }`; endpoints are removed on 404/410 from the push service.
- Permission UX: never ask on first visit. Ask after the user creates their first reminder ("Want a nudge when it's time?"), with a soft pre-prompt before the browser dialog.
- iOS: Web Push works only for **installed** PWAs (Add to Home Screen), so show install guidance there. Native push comes with the mobile apps (plan 15).
- Payload: minimal (type, i18n code, params, deep link); the text is rendered in the service worker in the user's language (bundle small translation tables per language in the SW).

## 11.5 Digests
- Daily (08:00 local) and weekly (Sunday 18:00 local, aligned with the plan 2 weekly report) jobs collect unread or undelivered items per user, render one email, and mark them delivered.
- Skip empty digests; respect quiet hours and preferences; cap at 1 digest per type per period.

## 11.6 Testing
- Template snapshot tests per language (HTML + text), link-signing tests, unsubscribe flows.
- Router unit tests (preferences × presence × quiet hours × caps), retry/backoff, idempotency.
- Mail catcher in dev/CI (**Mailpit** container in docker-compose); a push test harness with a mocked push service.
- Seed-list deliverability checks (Gmail, Outlook, Yahoo, iCloud) before launch; monitor bounce rate < 2 %, spam complaints < 0.1 %.

## 11.7 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Email adapter (SMTP) + self-hosted Postfix/OpenDKIM + domain auth (SPF/DKIM/DMARC/PTR) + MJML pipeline + verification/reset/security templates (en/ru/es) + email tokens | 4 d |
| 2 | Delivery router + `deliveries` + retries + preferences enforcement + quiet hours | 3 d |
| 3 | Web Push: VAPID, service worker, subscriptions, permission UX, deep links | 3 d |
| 4 | Digests (daily/weekly), in-house bounce (VERP/DSN) + complaint handling, inbound mailbox job, one-click unsubscribe | 3 d |
| **Total** | | **≈ 13 dev-days** |

Dependencies: plan 8 (inbox/notify), plan 12 (jobs), plan 1 (translations), plan 4 (PWA), plan 13 (consent).
