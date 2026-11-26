"""New-device login alerts (plans/11 I-11.05). Password-changed alerts are sent by set_password().

A device is identified by a hash of its User-Agent, remembered per user in
`login_devices` for 180 days. The first device ever (sign-up) is recorded silently;
a login from a device that isn't known yet emails the user.
"""
import datetime
import hashlib

from flask import request

from auth.verification import app_link
from db.connection import get_db
from email_delivery.outbox import send_email_later

DEVICES = "login_devices"
REMEMBER = datetime.timedelta(days=180)


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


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
    now = _now()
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
            "time": _now().strftime("%d %b %Y, %H:%M UTC"),
            "device": device_label(ua),
            "sessions_link": app_link("/settings/security"),
        }, category="security")
        from notifications import producers   # I-08.18: also in the inbox (the email above stays the guarantee)
        producers.new_login(user_doc["_id"], device_label(ua))
