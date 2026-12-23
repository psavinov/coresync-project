# Support tickets

Task I-14.11 (plans/14 §14.4). Code: `backend/src/support/` (`service.py`, `admin_controller.py`). Feedback, bug
reports, feature requests and support mail all land in `support_tickets`: from the in-app widget (I-14.12) and the
support mailbox (I-11.13), both through `support.service.create_ticket`.

## Admin API (`/api/v1/admin/*` gate: admin role, MFA, fresh login)

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/tickets?status=open&type=bug&assignee=<id>\|none&email=&user_id=&limit=&before=` | Newest activity first, no message bodies; `next_before` pages |
| `GET /api/v1/admin/tickets/<id>` | The ticket with its messages |
| `PATCH /api/v1/admin/tickets/<id>` | `{"status": "open\|pending\|resolved\|closed", "assignee": "<staff user id>" \| null}` |
| `GET /api/v1/admin/tickets/<id>/attachments/<attachment id>` | A widget screenshot, as a download (`ticket.attachment` audit) |
| `POST /api/v1/admin/tickets/<id>/replies` | `{"body": "…"}`: emailed (`support_reply`, the user's language, Reply-To `SUPPORT_EMAIL`), stored, status → `pending` |

## In-app widget (I-14.12)

Help menu (profile menu → Help & feedback) → *Send feedback*, *Report a bug* or *Request a feature*. The SPA posts
`POST /api/v1/support/tickets` `{type: feedback|bug|feature, body, subject?, context, screenshot?}` (signed in, 10 per
hour per IP). The ticket gets `source: widget`, the account's email, and the context (app version `VITE_RELEASE`,
route without query/hash, locale, theme, the request id of the last failed API call). A screenshot is optional: a
PNG/JPEG/WebP the user picks, ≤ 2 MB, decoded and saved again as WebP (so staff never open the original file) in the ticket's `attachments` (never in
lists or the ticket detail; download it through the attachment endpoint).

## Support mailbox (I-11.13)

The worker reads the support@ mailbox over IMAP every 5 minutes (`jobs/support_mailbox.py`, rules in
`support/inbound.py`); set `SUPPORT_IMAP_HOST` / `_PORT` / `_USER` / `_PASSWORD` / `_SSL` (empty host = off). Each
new message is filed and deleted from the mailbox:

- **Continues a ticket** when In-Reply-To/References name one of our replies (their Message-ID is
  `<support.<ticket id>.<message id>@<support domain>>`) or an earlier email on a ticket, or the subject has
  `[#<ref>]`, and the sender is the ticket's address. The text is appended (quoted history cut), a `pending` or
  `resolved` ticket reopens. Closed tickets aren't reopened: the mail opens a new ticket.
- **Otherwise a new ticket** (`source: email`, `type: support`), linked to the account with that address only when
  the sender is verified (below). Reply-To wins over From for the ticket's address.
- **Sender verification (SF-019).** Set `SUPPORT_AUTHSERV_ID` to the authserv-id of the server that receives
  support@ mail (the first word of the `Authentication-Results` header it adds, e.g. `mx.google.com` for a Google
  Workspace mailbox or your Postfix/OpenDMARC host name). A mail is `sender_verified: true` when the **topmost**
  `Authentication-Results` header carries that id and shows `dmarc=pass` for the From domain or an aligned
  `dkim=pass` (no `dmarc=fail`), and Reply-To (if any) equals From. Otherwise the ticket gets `user_id: null`,
  `sender_verified: false`, and it can't be continued into a verified ticket. Unset = nothing is verified. The
  receiving server must put its results in a single header at the top (Google, Microsoft, Rspamd do).
- **Ignored:** auto-replies / bulk (Auto-Submitted, Precedence, X-Autoreply), mailer-daemon/postmaster/no-reply
  senders, and our own addresses (no autoresponder loops). A Message-ID already filed is skipped.
- Attachments are not kept; the message says how many there were. A message that fails to parse stays in the
  mailbox (seen) and is logged.

Staff replies carry In-Reply-To/References to the user's latest email, so they thread in the user's mail client.
Locally: `docker compose --profile mail up -d greenmail` (user `support`/`support`, IMAP :3143, SMTP :3025), then
`SUPPORT_IMAP_HOST=greenmail SUPPORT_IMAP_PORT=3143 SUPPORT_IMAP_USER=support SUPPORT_IMAP_PASSWORD=support` on
the worker.

**Identity check before account actions.** A ticket or message with `sender_verified: false` (or no
`sender_verified` at all on an email ticket filed before the sender check existed) proves nothing about who wrote it. Never delete an
account, change an email, end sessions, turn off MFA or share account data on an email request alone: reply asking
the person to sign in and use the in-app setting (or open a ticket from the in-app widget, which is signed in). For
a reported takeover, staff can end the account's sessions (`DELETE /api/v1/admin/users/<id>/sessions?note=…`, SF-005)
after checking the report through the widget or a verified sender.

Statuses: `open` (new / user wrote back) → `pending` (we replied, waiting) → `resolved` / `closed`. Assignees must hold
`admin.access` or `moderation.access`.

## Account help during the beta (BR-15)

Every call needs a `reason` (the ticket id or what the person asked, 3–500 characters), which goes into the audit
entry. None of them shows values, goals, actions, notes or chat.

| Request | Use it when |
|---------|-------------|
| `GET /api/v1/admin/accounts?email=&reason=` | First step on any account ticket: sign-in methods (password, Google, passkeys, two-step and codes left), whether the address is confirmed or bouncing, a pending address change, plan roles, flag values and cohorts, invite code, session count, tickets and the last 10 error groups with their request ids (search the logs by request id). |
| `POST /api/v1/admin/users/<id>/verification-email` `{"reason"}` | "I never got the confirmation email." Check `email.undeliverable` first: a bouncing address gets nothing (see mass-bounce.md). |
| `DELETE /api/v1/admin/users/<id>/sessions?note=` | Reported account takeover: signs them out everywhere. |
| `DELETE /api/v1/admin/users/<id>/mfa?reason=` | Locked out of two-step with no recovery codes. **Check identity first:** the request must come from the account address, and the person answers two of: when they signed up (month), their invite code, the name of one value. Never reset on a request from another address. Every session ends and the address gets the "two-step was turned off" email. |
| `PUT /api/v1/admin/users/<id>/cohorts` | Add or remove a tester from a cohort (for example `beta` for Community once it opens). |

Password reset and data export stay self-service (the "Forgot password" link and Settings → Data); support never
sets a password or sends someone's data.

### Canned replies

Keep these short, in the tester's language, and sign with a first name.

**English**


- **Thanks, logged:** "Thanks for telling us. We've logged it as T-<id> and will write again when it's fixed. Nothing you saved is lost."
- **Fixed:** "This is fixed in today's update. Reload the page (or close and reopen the app) and let us know if you still see it."
- **Known issue:** "We know about this one and it's on the list for the next update. Until then: <workaround>."
- **Can't reproduce:** "We couldn't make this happen on our side. Could you tell us what you clicked just before, and which browser or phone you use? A screenshot helps."
- **Feature idea:** "Thanks, good idea. We've added it to the list we read before planning each update."
- **Community not open:** "Community (contacts and chat) opens to beta testers in a later wave. You'll get an email when it does."

**Español**

- **Registrado:** "Gracias por contárnoslo. Lo hemos registrado como T-<id> y te escribiremos cuando esté resuelto. No se ha perdido nada de lo que guardaste."
- **Resuelto:** "Esto queda resuelto con la actualización de hoy. Recarga la página (o cierra y vuelve a abrir la app) y dinos si lo sigues viendo."
- **Problema conocido:** "Ya lo tenemos localizado y entra en la próxima actualización. Mientras tanto: <solución>."
- **No lo reproducimos:** "No hemos conseguido que nos pase. ¿Nos cuentas qué pulsaste justo antes y qué navegador o móvil usas? Una captura ayuda mucho."
- **Idea:** "Gracias, buena idea. La hemos añadido a la lista que revisamos antes de planificar cada actualización."
- **Comunidad aún cerrada:** "La Comunidad (contactos y chat) se abrirá a quienes prueban la beta en una fase posterior. Te avisaremos por correo."

**Русский**

- **Записали:** "Спасибо, что написали. Мы записали это как T-<id> и напишем, когда исправим. Всё, что вы сохранили, на месте."
- **Исправлено:** "Это исправлено в сегодняшнем обновлении. Перезагрузите страницу (или закройте и снова откройте приложение) и напишите, если проблема останется."
- **Известная проблема:** "Мы знаем об этом, исправление войдёт в следующее обновление. Пока можно так: <обходной путь>."
- **Не воспроизводится:** "У нас не получилось это повторить. Расскажите, пожалуйста, что вы нажали перед этим и в каком браузере или на каком телефоне. Скриншот очень поможет."
- **Идея:** "Спасибо, хорошая идея. Мы добавили её в список, который смотрим перед планированием каждого обновления."
- **Сообщество ещё закрыто:** "Сообщество (контакты и чат) откроется для участников беты на следующем этапе. Мы пришлём письмо, когда это случится."

## Audit

Every call is in `audit_log` as `admin.call`. Person-level access is recorded on its own: `ticket.view` (opening a
ticket), `ticket.lookup` (listing by `email` / `user_id`), `ticket.update`, `ticket.reply`. Audit entries hold ids
and status fields, never message text. Search them with `GET /api/v1/admin/audit?action=ticket.view`.

## Privacy

Tickets are the user's data: in the data export and erased with the account. The app context attached to a ticket
is limited to app version, route, locale, theme and request id; screenshots are only what the user chose to attach. Checked: a reply sent through the local
SMTP backend arrived in Mailpit with Reply-To `support@coresync.me`.
