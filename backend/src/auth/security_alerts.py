"""New-device login alerts (plans/11 I-11.05) and sign-in factor change alerts (SF-007). Password-changed alerts are
sent by set_password().

A device is identified by a hash of its User-Agent, remembered per user in
`login_devices` for 180 days. The first device ever (sign-up) is recorded silently;
a login from a device that isn't known yet emails the user.
"""
import datetime
import hashlib
import logging

from flask import has_request_context, request

from auth.verification import app_link
from db.connection import get_db
from email_delivery.outbox import send_email_later
from util.time_util import format_email_date, utcnow

DEVICES = "login_devices"
REMEMBER = datetime.timedelta(days=180)


def device_label(user_agent):
    ua = user_agent or ""
    browser = next((name for key, name in (("Edg/", "Edge"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"),
                                           ("Safari/", "Safari")) if key in ua), "A browser")
    system = next((name for key, name in (("iPhone", "iOS"), ("iPad", "iOS"), ("Android", "Android"),
                                          ("Mac OS X", "macOS"), ("Windows", "Windows"), ("Linux", "Linux"))
                   if key in ua), "an unknown system")
    return f"{browser} on {system}"


def remember_device(user_id, user_agent=None):
    """Record the device; returns True if it was not known before."""
    ua = request.headers.get("User-Agent", "") if user_agent is None else user_agent
    key = f"{user_id}:{hashlib.sha256(ua.encode()).hexdigest()[:32]}"
    now = utcnow()
    result = get_db()[DEVICES].update_one(
        {"_id": key},
        {"$set": {"user_id": user_id, "last_seen": now, "expires_at": now + REMEMBER},
         "$setOnInsert": {"first_seen": now}},
        upsert=True)
    return result.upserted_id is not None


def on_login(user_doc):
    """Call after a successful login (password, Google, Facebook)."""
    had_devices = get_db()[DEVICES].count_documents({"user_id": user_doc["_id"]}, limit=1) > 0
    ua = request.headers.get("User-Agent", "")
    if remember_device(user_doc["_id"], ua) and had_devices:
        send_email_later("new_login", user_doc["email"], user_doc.get("language") or "en", {
            "name": user_doc.get("name") or "",
            "time": format_email_date(utcnow(), user_doc.get("language") or "en", with_time=True),
            "device": device_label(ua),
            "sessions_link": app_link("/settings/security"),
        }, category="security")
        from notifications import producers   # I-08.18: also in the inbox (the email above stays the guarantee)
        producers.new_login(user_doc["_id"], device_label(ua))


# SF-007: every change to a sign-in factor emails the account address (transactional, `security` category: no
# opt-out), next to the in-app `security.alert`, so a stolen session can't quietly add a passkey or turn MFA off.
FACTOR_CHANGES = {
    "mfa_enabled": {"en": "two-step verification was turned on", "ru": "включена двухэтапная проверка",
                    "es": "se activó la verificación en dos pasos"},
    "mfa_disabled": {"en": "two-step verification was turned off", "ru": "двухэтапная проверка отключена",
                     "es": "se desactivó la verificación en dos pasos"},
    "mfa_recovery_codes_changed": {"en": "new recovery codes were created (the old ones no longer work)",
                                   "ru": "созданы новые коды восстановления (старые больше не действуют)",
                                   "es": "se crearon nuevos códigos de recuperación (los anteriores ya no sirven)"},
    "recovery_code_used": {"en": "a recovery code was used to sign in", "ru": "для входа использован код восстановления",
                           "es": "se usó un código de recuperación para iniciar sesión"},
    "passkey_added": {"en": "a passkey was added", "ru": "добавлен ключ доступа", "es": "se añadió una llave de acceso"},
    "passkey_removed": {"en": "a passkey was removed", "ru": "удалён ключ доступа", "es": "se eliminó una llave de acceso"},
}


def factor_changed(user_id, kind):
    """Email the account address about a sign-in factor change (`kind` as in FACTOR_CHANGES). Never raises: the
    change itself has already been made and the in-app alert is still recorded."""
    try:
        user = get_db().users.find_one({"_id": user_id}, {"email": 1, "name": 1, "language": 1})
        if not user or not user.get("email"):
            return
        lang = user.get("language") if user.get("language") in ("en", "ru", "es") else "en"
        ua = request.headers.get("User-Agent", "") if has_request_context() else ""
        send_email_later("security_factor_changed", user["email"], lang, {
            "name": user.get("name") or "",
            "change": FACTOR_CHANGES[kind][lang],
            "time": format_email_date(utcnow(), lang, with_time=True),
            "device": device_label(ua),
            "link": app_link("/settings/security"),
        }, category="security")
    except Exception:
        logging.getLogger(__name__).exception("could not send the %s security email", kind)
