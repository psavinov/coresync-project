"""Daily and weekly digest emails (I-11.08, plans/11 §11.5).

The router (I-11.07) leaves notifications whose email preference is `daily` / `weekly` as pending `deliveries`
with `digest: <frequency>`. Per user a `schedules` row (kind `digest_daily` 08:00 local, `digest_weekly` Sunday
18:00 local) runs `send_digest()`, which:

* skips items the user already read in the app (marked `suppressed: seen`),
* sends nothing when nothing is left, inside quiet hours (items wait for the next digest), or when the user
  unsubscribed from digests / the address bounces,
* otherwise renders one email (`digest` template) and marks those deliveries sent;
* never sends two digests of a frequency for the same period (`digests` collection, `_id` user:frequency:period).
"""
import logging

from pymongo.errors import DuplicateKeyError

from email_delivery import bounces, unsubscribe
from jobs.schedules import next_daily_run, next_weekly_run, remove_schedule, upsert_schedule
from notifications import preferences, repository
from util import deliveries
from util.reminder_schedule import user_timezone
from util.time_util import UTC, utcnow

log = logging.getLogger(__name__)

KINDS = {"daily": "digest_daily", "weekly": "digest_weekly"}
DAILY_HOUR, WEEKLY_DAY, WEEKLY_HOUR = 8, 6, 18
MAX_LINES = 20
LINES = {
    "en": {"REMINDER_DUE": "Reminder: {summary}", "MORNING_SUMMARY": "{summary}", "REPORT_READY": "Your weekly report is ready", "AI_WEEKLY_SUMMARY": "Your AI weekly recap is ready",
           "ROLE_CHANGED": "Your plan changed to {new}", "NEW_LOGIN": "New login from {device}",
           "PASSWORD_CHANGED": "Your password was changed", "EMAIL_CHANGED": "Your email address was changed",
           "MFA_ENABLED": "Two-step verification was turned on", "MFA_DISABLED": "Two-step verification was turned off", "MFA_RECOVERY_CODES_CHANGED": "New recovery codes were created", "RECOVERY_CODE_USED": "A recovery code was used to sign in",
           "PASSKEY_ADDED": "A passkey was added to your account", "PASSKEY_REMOVED": "A passkey was removed from your account",
           "INVITE_RECEIVED": "Someone from the community sent you an invite", "INVITE_ACCEPTED": "Your community invite was accepted", "MESSAGE_RECEIVED": "{name} sent you a message",
           "_": "New notification", "_more": "…and {count} more"},
    "ru": {"REMINDER_DUE": "Напоминание: {summary}", "MORNING_SUMMARY": "{summary}", "REPORT_READY": "Ваш еженедельный отчёт готов", "AI_WEEKLY_SUMMARY": "Ваши итоги недели от ИИ готовы",
           "ROLE_CHANGED": "Ваш тариф изменён на {new}", "NEW_LOGIN": "Новый вход: {device}",
           "PASSWORD_CHANGED": "Ваш пароль изменён", "EMAIL_CHANGED": "Ваш адрес почты изменён",
           "MFA_ENABLED": "Двухэтапная проверка включена", "MFA_DISABLED": "Двухэтапная проверка отключена", "MFA_RECOVERY_CODES_CHANGED": "Созданы новые коды восстановления", "RECOVERY_CODE_USED": "Для входа использован код восстановления",
           "PASSKEY_ADDED": "К аккаунту добавлен ключ доступа", "PASSKEY_REMOVED": "Из аккаунта удалён ключ доступа",
           "INVITE_RECEIVED": "Кто-то из сообщества отправил вам приглашение", "INVITE_ACCEPTED": "Ваше приглашение в сообществе приняли", "MESSAGE_RECEIVED": "{name} написал(а) вам сообщение",
           "_": "Новое уведомление", "_more": "…и ещё {count}"},
    "es": {"REMINDER_DUE": "Recordatorio: {summary}", "MORNING_SUMMARY": "{summary}", "REPORT_READY": "Tu informe semanal está listo", "AI_WEEKLY_SUMMARY": "Tu resumen semanal de IA está listo",
           "ROLE_CHANGED": "Tu plan ha cambiado a {new}", "NEW_LOGIN": "Nuevo inicio de sesión desde {device}",
           "PASSWORD_CHANGED": "Tu contraseña ha cambiado", "EMAIL_CHANGED": "Tu correo electrónico ha cambiado",
           "MFA_ENABLED": "Se activó la verificación en dos pasos", "MFA_DISABLED": "Se desactivó la verificación en dos pasos", "MFA_RECOVERY_CODES_CHANGED": "Se crearon nuevos códigos de recuperación", "RECOVERY_CODE_USED": "Se usó un código de recuperación para iniciar sesión",
           "PASSKEY_ADDED": "Se añadió una llave de acceso a tu cuenta", "PASSKEY_REMOVED": "Se eliminó una llave de acceso de tu cuenta",
           "INVITE_RECEIVED": "Alguien de la comunidad te ha enviado una invitación", "INVITE_ACCEPTED": "Han aceptado tu invitación de la comunidad", "MESSAGE_RECEIVED": "{name} te ha enviado un mensaje",
           "_": "Nueva notificación", "_more": "…y {count} más"},
}
PERIOD = {"en": {"daily": "today", "weekly": "this week"}, "ru": {"daily": "за сегодня", "weekly": "за неделю"},
          "es": {"daily": "hoy", "weekly": "esta semana"}}


def line_for(notification, lang):
    texts = LINES.get(lang, LINES["en"])
    template = texts.get(notification["i18n"]["code"], texts["_"])
    try:
        return template.format(**notification["i18n"].get("params", {}))
    except (KeyError, IndexError):
        return texts["_"]


def next_run(frequency, tz_name, after):
    if frequency == "daily":
        return next_daily_run(after, tz_name, DAILY_HOUR)
    return next_weekly_run(after, tz_name, WEEKLY_DAY, WEEKLY_HOUR)


def ensure_schedules(db, now=None):
    """A schedule row per user and frequency they use for any type; rows they no longer need are removed."""
    now = now or utcnow()
    have = {(r["kind"], r["user_id"]) for r in db.schedules.find({"kind": {"$in": list(KINDS.values())}})}
    for user in db.users.find({}, {"timezone": 1}):
        prefs = preferences.get(db, user["_id"])
        used = {channels["email"] for channels in prefs["types"].values()}
        tz = user_timezone(user).key
        for frequency, kind in KINDS.items():
            if frequency in used and (kind, user["_id"]) not in have:
                upsert_schedule(db, kind, user["_id"], next_run(frequency, tz, now), tz)
            elif frequency not in used and (kind, user["_id"]) in have:
                remove_schedule(db, kind, user["_id"])


def send_digest(db, user_id, frequency, run_at, now=None):
    """Returns "sent", "empty", "quiet", "opted_out", "undeliverable", "exists" or "unknown_user"."""
    from email_delivery.sender import get_email_sender
    from auth.verification import app_link
    now = now or utcnow()
    user = db.users.find_one({"_id": user_id})
    if user is None:
        return "unknown_user"
    tz = user_timezone(user)
    local = run_at.replace(tzinfo=UTC).astimezone(tz)
    period = local.date().isoformat()
    pending = list(db.deliveries.find({"user_id": user_id, "channel": "email", "digest": frequency,
                                       "status": deliveries.PENDING}))
    items = []
    for record in pending:
        notification = db[repository.COLLECTION].find_one({"_id": record["notification_id"]})
        if notification is None or notification.get("read_at"):
            deliveries.mark_suppressed(db, record["notification_id"], "email", "seen", now)
            continue
        items.append(notification)
    if not items:
        return "empty"
    if preferences.in_quiet_hours(preferences.get(db, user_id), local.time()):
        return "quiet"                                   # they stay pending for the next digest
    if bounces.is_undeliverable(user):
        return "undeliverable"
    if not unsubscribe.wants(user, "digest"):
        for n in items:
            deliveries.mark_suppressed(db, n["_id"], "email", "opted_out", now)
        return "opted_out"
    try:
        db.digests.insert_one({"_id": f"{user_id}:{frequency}:{period}", "user_id": user_id, "sent_at": now,
                               "count": len(items)})
    except DuplicateKeyError:
        return "exists"
    lang = user.get("language") if user.get("language") in LINES else "en"
    items.sort(key=lambda n: n["_id"])
    lines = [line_for(n, lang) for n in items[:MAX_LINES]]
    if len(items) > MAX_LINES:
        lines.append(LINES[lang]["_more"].format(count=len(items) - MAX_LINES))
    provider_id = get_email_sender().send(
        "digest", user["email"], lang,
        {"name": user.get("name") or "", "period": PERIOD[lang][frequency], "lines": lines,
         "link": app_link("/app"), "settings_link": app_link("/settings/notifications")},
        category="digest", headers=unsubscribe.headers(user_id, "digest"),
        return_path=bounces.verp_address(user_id))
    for n in items:
        if deliveries.begin_attempt(db, n["_id"], "email", now):
            deliveries.mark_sent(db, n["_id"], "email", provider_id, now)
        repository.mark_delivered(db, n["_id"], "email", now)
    return "sent"
