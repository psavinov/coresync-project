# Security incident and personal-data breach (SF-032)

For anything that may have exposed, changed, lost or locked away personal data, or let someone into an account or a
staff tool who shouldn't be there. Legal basis: GDPR Art. 33 (tell the AEPD within **72 hours**), Art. 34 (tell the
people affected when the risk to them is high), Art. 33(5) (record **every** breach, notified or not). CoreSync is the
controller; the product holds special-category data (values, goals, notes and chat can reveal health, beliefs,
sexuality or family), so assume the risk is at least "a risk" until the assessment says otherwise.

Shorthand (`C`, `APP`, `mongo`, `redis`) is defined in [README.md](README.md).

## Security alerts that point here (OB-14)

| Alert | First check | Escalate when |
|-------|-------------|---------------|
| `RateLimitBreaches` | which limiter (`coresync_rate_limit_hits_total` by `limiter`) in the Auth and abuse dashboard; one noisy client or a spread attack | it continues after the limit and a block at the proxy; start step 1 |
| `UnauthorizedSurge`, `LoginFailureBurst`, `LoginThrottleActive` | Auth and abuse dashboard: failures by reason, share of 401 | a successful login follows the failures for the same account (step 2, contain) |
| `StaffRoleGranted` (daily digest) | was a grant expected? compare with the change log of the owners | nobody asked for it: treat as a staff-account takeover (step 1) |
| `AuthorizationDenialSpike`, `StaffAccessDenied` | Staff and admin activity dashboard: which route, which role | repeated denials from one account |
| `RefreshTokenReuse` / `…Burst` | token reuse means a stolen session; revoke the user's sessions | the burst alert, or several users |

## 0. Before an incident (keep current; check at each quarterly review)

| What | Value | Owner check |
|------|-------|-------------|
| Incident lead (decides, notifies) | **‹fill: name, phone›** | ☐ |
| Deputy (when the lead is unreachable for 2 h) | **‹fill: name, phone›** | ☐ |
| Controller details for the AEPD form | **‹fill: as in the privacy policy, see docs/legal-entity.md›** | ☐ |
| Privacy contact (Art. 33(3)(b)) | info@coresync.me; DPO: **‹none appointed / fill›** | ☐ |
| Security inbox (security.txt) | security@coresync.me, read by **‹fill›** at least every working day | ☐ |
| AEPD access | the lead's **digital certificate / Cl@ve** works on the AEPD electronic office (sedeagpd.gob.es); test it once a year: getting one takes days, longer than the 72 h | ☐ |
| Hosting, DNS, mail and storage providers' security contacts | **‹fill per provider (see docs/deployment-options.md for the chosen option)›** | ☐ |
| Legal advice | **‹fill: lawyer / firm›** | ☐ |

Keep a printed or offline copy of this page and the contacts: the incident may take the wiki, mail or laptop down.

## 1. Start the clock and the record (first 30 minutes)

1. **T0** = the moment we are reasonably sure a security incident has affected personal data ("become aware",
   Art. 33(1)). Suspicion alone isn't T0, but investigating it must start at once. Write T0 down in UTC.
2. Open an entry in the [breach register](breach-register.md) now and keep it updated as you go (who did what, when).
   Even a false alarm gets a one-line entry.
3. Name the incident lead (section 0); one person decides and talks to the outside.
4. Use a channel the attacker can't read if staff accounts, email or the laptop may be compromised (phone, Signal).

## 2. Contain (stop it getting worse) — save evidence first

Before you change anything, copy the evidence that a fix or restart would destroy:

```sh
mkdir -p ~/incident-$(date -u +%Y%m%dT%H%MZ) && cd "$_"
$C logs --since 168h --timestamps api events worker scheduler proxy > app-logs.txt     # container logs (rotation!)
mongo 'db.audit_log.find({at: {$gte: new Date(Date.now() - 30*864e5)}}).sort({at: 1}).forEach(d => printjson(d))' > audit_log.json
mongo 'db.error_events.find().sort({last_seen: -1}).limit(500).forEach(d => printjson(d))' > error_events.json
```

Keep these files encrypted and out of the repo (they contain hashed ids and IP hashes).

Then, depending on what happened (each step is safe to repeat):

| Situation | Action |
|-----------|--------|
| One account taken over | `DELETE /api/v1/admin/users/<id>/sessions?note=<register ref>` (SF-005: ends every session, bumps `token_version`, cancels a pending email change). Ask the owner to reset the password through the normal link. |
| A staff account compromised | revoke the staff role (`DELETE /api/v1/admin/users/<id>/roles/<role>`, or `python -m scripts.revoke_role` if the admin API is not trusted), end its sessions as above, restrict `ADMIN_IP_ALLOWLIST` to the lead's address, review `audit_log` for that actor ([rbac.md](../security/rbac.md)). |
| Many accounts / unknown scope | log everyone out: `mongo 'db.users.updateMany({}, {$inc: {token_version: 1}}); db.sessions.deleteMany({})'`. |
| A secret leaked (keys, DB/Redis passwords, SMTP, IMAP, storage, backup passphrase) | follow [secret-rotation.md](secret-rotation.md) "Emergency rotation"; for webhook signing secrets, owners rotate theirs. |
| Abuse in progress from known addresses | block them at the proxy / firewall; tighten rate limits if needed. |
| Mail sent in our name | pause the email queue ([job-backlog.md](job-backlog.md)); check `MAIL_MYNETWORKS` on Postfix (SF-028). |
| Data destroyed or corrupted | stop writes if possible, then [backup-restore.md](backup-restore.md) (the restore re-applies the deletion ledger). |
| A processor (host, mail, storage provider) reports a breach | they must tell us without undue delay (Art. 33(2)); T0 is when they told us. Ask for scope in writing. |

## 3. Assess (decide what the breach is and how bad)

Find out, and write in the register:

- **What happened:** confidentiality (seen/copied), integrity (changed), availability (lost or locked).
- **Which data and whose:** use the categories below; count people (`mongo 'db.users.countDocuments({...})'`) and
  records. Mark special-category data and anyone under 18 (users must be 16+; `date_of_birth` tells).
- **Was it protected?** Encrypted with keys the attacker didn't get = much lower risk (Art. 34(3)(a)).
- **Evidence sources:** security log (`coresync.security` events: `login_succeeded`, `login_failed`,
  `login_throttled`, `admin_denied`, `authz_denied`, `reauth_*`, `mfa_*`, `passkey_*`, `staff_role_granted`,
  `staff_sessions_ended`, `staff_mfa_reset`, `limit_reached`); the user field is `user_hash(user_id, SECRET_KEY)`
  (`util/logging_setup.py`), so compute it for the ids you investigate; `audit_log` (every staff call: actor, target,
  path, hashed IP); access logs; `error_events`; Prometheus / Grafana.

| Area | Data | Special category? | Stored |
|------|------|-------------------|--------|
| Account (`users`) | email, name, date of birth, language, time zone; password hash (bcrypt); MFA secret; consents | no (contact + identity) | MFA secret encrypted; password hashed |
| Plan (`values`, `goals`, `actions`, `action_logs`, `reports`, `ai_cache`) | free-text titles, notes, check-ins, weekly summaries | **yes, can reveal health, beliefs, family, sexuality** | plain in Mongo (encrypted disk/backups only) |
| Profile (`profiles`) | display name, handle, bio, pronouns, life stage, city, avatar | **partly** (pronouns, life stage) | plain |
| Community chat (`messages`, `conversations`) | message bodies and previews | **yes** (free text) | encrypted (`CHAT_ENCRYPTION_KEY`) |
| Social graph (contacts, invites, blocks, reports) | who is in contact with whom, report texts | possibly | plain |
| Support (`support_tickets`) | email, free-text messages, app context, screenshots | possibly | plain |
| Security material (`sessions`, `devices`, `passkeys`, `calendar_feeds`, `webhooks`) | refresh hashes, push tokens, passkey public keys, encrypted feed tokens / webhook secrets | no, but enables account access | hashed or encrypted |
| Analytics (`events`) | pseudonymous usage events | no | pseudonymous |
| Backups (`scripts/backup.sh`) | all of the above | yes | AES-256-GCM (`BACKUP_PASSPHRASE`) |

**Decide** (write the reasons in the register, Art. 33(5)):

| Outcome | When (examples) | Do |
|---------|-----------------|----|
| **No risk** | data encrypted and the key safe; a test account only; access by staff acting within their role | register only |
| **Risk** | contact data or account data of real users exposed; short outage with data loss restored from backup | register + **AEPD within 72 h of T0** |
| **High risk** | special-category content (plan, notes, chat) readable by others; credentials or sessions that let accounts be used; many people; minors | register + AEPD + **tell the people affected without undue delay** |

The AEPD's own tools help with borderline cases: *Asesora Brecha* (must we notify the AEPD?) and *Comunica-Brecha
RGPD* (must we tell the people?), both on aepd.es. When unsure, notify: a notification that turns out unnecessary
costs little; a missed one is an infringement of its own.

## 4. Notify the AEPD (by T0 + 72 h)

On the AEPD electronic office (sedeagpd.gob.es → *Notificación de brechas de datos personales*), signed with the
lead's certificate. If not everything is known yet, notify what is known and complete it later (Art. 33(4)); if late,
say why. The form needs (Art. 33(3)):

- [ ] what happened, when, how it was found; whether it is ongoing
- [ ] categories and approximate number of **people** and of **records**; special-category data yes/no
- [ ] contact point (section 0)
- [ ] likely consequences for the people
- [ ] measures taken and planned (containment, rotation, notice to users)
- [ ] whether the people are told, when and how (or why not, Art. 34(3))

Save the submission receipt (justificante) with the register entry.

## 5. Tell the people affected (high risk)

In clear, plain language, in each user's language (`users.language`: en / ru / es), by email from
security@coresync.me, one message per person (never a visible list of recipients), plus an in-app notice if the app
is up. Get the list with a Mongo query on the affected ids and record it (count, not addresses) in the register.
Sending to more than a few hundred people needs a one-off template in the app's outbox: ask the developer on call
early; it fits in the 72 h if started on day 1. If individual notice is impossible or disproportionate, publish a
notice on the website instead (Art. 34(3)(c)).

Templates (fill the ‹›; keep the four parts: what happened, what it means, what we did, what you can do):

**English**

> Subject: Important: a security incident affecting your CoreSync account
>
> Hello,
>
> On ‹date› we found that ‹what happened, in one or two plain sentences›. This affected your ‹data, e.g. email address
> and the goals and notes you wrote in the app›. ‹Not affected: e.g. your password, which we store only as a hash.›
>
> What this may mean for you: ‹likely consequences, e.g. someone may have read your notes; you may get phishing emails›.
>
> What we did: ‹containment, e.g. we closed the gap on ‹date›, signed everyone out and reported the incident to the
> Spanish data protection authority (AEPD)›.
>
> What you can do: ‹e.g. sign in and change your password; turn on two-step verification in Settings › Security; be
> careful with emails asking for your password: we never ask for it›.
>
> We are sorry. Questions: reply to this email or write to info@coresync.me. You can also complain to the AEPD
> (www.aepd.es).
>
> The CoreSync team

**Español**

> Asunto: Importante: un incidente de seguridad que afecta a tu cuenta de CoreSync
>
> Hola:
>
> El ‹fecha› detectamos que ‹qué pasó, en una o dos frases sencillas›. Esto afectó a ‹datos, p. ej. tu dirección de
> correo y los objetivos y notas que escribiste en la app›. ‹No afectado: p. ej. tu contraseña, que solo guardamos
> cifrada mediante hash.›
>
> Qué puede significar para ti: ‹consecuencias probables, p. ej. alguien pudo leer tus notas; podrías recibir correos
> de phishing›.
>
> Qué hemos hecho: ‹medidas, p. ej. cerramos el fallo el ‹fecha›, cerramos todas las sesiones y comunicamos el incidente
> a la Agencia Española de Protección de Datos (AEPD)›.
>
> Qué puedes hacer: ‹p. ej. inicia sesión y cambia tu contraseña; activa la verificación en dos pasos en Ajustes ›
> Seguridad; desconfía de correos que te pidan la contraseña: nunca te la pediremos›.
>
> Lo sentimos. Si tienes preguntas, responde a este correo o escribe a info@coresync.me. También puedes reclamar ante
> la AEPD (www.aepd.es).
>
> El equipo de CoreSync

**Русский**

> Тема: Важно: инцидент безопасности, затрагивающий ваш аккаунт CoreSync
>
> Здравствуйте!
>
> ‹дата› мы обнаружили, что ‹что произошло, одним-двумя простыми предложениями›. Это затронуло ‹данные, например ваш
> адрес электронной почты и цели и заметки, которые вы записали в приложении›. ‹Не затронуто: например ваш пароль — мы
> храним только его хеш.›
>
> Что это может означать для вас: ‹вероятные последствия, например кто-то мог прочитать ваши заметки; возможны
> фишинговые письма›.
>
> Что мы сделали: ‹меры, например ‹дата› мы устранили уязвимость, завершили все сеансы и сообщили об инциденте в
> испанское агентство по защите данных (AEPD)›.
>
> Что можете сделать вы: ‹например войдите и смените пароль; включите двухэтапную проверку в Настройки › Безопасность;
> не доверяйте письмам с просьбой назвать пароль — мы никогда его не спрашиваем›.
>
> Приносим извинения. Вопросы: ответьте на это письмо или напишите на info@coresync.me. Вы также можете подать жалобу в
> AEPD (www.aepd.es).
>
> Команда CoreSync

## 6. Close

- [ ] Register entry complete: facts, effects, remedial action, decisions and reasons (Art. 33(5)); AEPD receipt and
      user-notice count attached.
- [ ] Root cause fixed with a regression test; a finding (`SF-NNN`) or bug (`B-NNN`) filed and linked.
- [ ] Post-mortem within 2 weeks (timeline, what worked, what to change); update the threat model, this runbook,
      the RoPA/DPIA and the privacy policy if the processing changed.
- [ ] Rotated secrets recorded; temporary measures (allow-lists, paused queues, IP blocks) reviewed and undone where
      no longer needed.

## Tabletop log

| Date | Scenario | Result | Gaps → action |
|------|----------|--------|---------------|
| | SR-20 scenario on this runbook (paper, Claude): a staff account's password and TOTP are phished; the attacker lists support tickets and user entitlements through admin routes from a new IP | _withheld: open item_ | _withheld: open item_ |
