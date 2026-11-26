"""One-click unsubscribe (I-11.09, plans/11 §11.2; RFC 8058, Gmail/Yahoo bulk-sender rules).

Non-transactional mail carries `List-Unsubscribe: <https://…/email/unsubscribe?t=…>` and
`List-Unsubscribe-Post: List-Unsubscribe=One-Click`. The token is signed (SECRET_KEY, its own salt) per user and
category and doesn't expire: links in old emails must keep working. Mail clients POST to the URL; a person
clicking the link gets a confirmation page whose button POSTs (a GET never unsubscribes, so link scanners can't).

Transactional categories (account, security, alerts) have no link and their tokens are refused.
Preferences: `users.email_preferences.<category> = false`; `marketing` also records a consent withdrawal.
"""
from flask import current_app
from itsdangerous import BadSignature, URLSafeSerializer

UNSUBSCRIBABLE = ("marketing", "digest", "reminders", "product")
SALT = "email-unsubscribe"


def is_unsubscribable(category):
    return category in UNSUBSCRIBABLE


def _serializer():
    keys = [current_app.config["secret_key"]]          # itsdangerous signs with the last, verifies with any
    if current_app.config.get("secret_key_previous"):
        keys.insert(0, current_app.config["secret_key_previous"])
    return URLSafeSerializer(keys, salt=SALT)


def make_token(user_id, category):
    if not is_unsubscribable(category):
        raise ValueError(f"{category!r} emails can't be unsubscribed")
    return _serializer().dumps({"u": user_id, "c": category})


def read_token(token):
    """(user_id, category) or None for a bad signature or a transactional category."""
    try:
        data = _serializer().loads(token or "")
    except BadSignature:
        return None
    if not isinstance(data, dict) or not is_unsubscribable(data.get("c")) or not data.get("u"):
        return None
    return data["u"], data["c"]


def unsubscribe_url(user_id, category):
    base = (current_app.config.get("api_base_url") or current_app.config.get("app_base_url")
            or "http://localhost:5000").rstrip("/")
    return f"{base}/email/unsubscribe?t={make_token(user_id, category)}"


def headers(user_id, category):
    """Headers for a non-transactional email; {} for transactional ones."""
    if not is_unsubscribable(category):
        return {}
    return {"List-Unsubscribe": f"<{unsubscribe_url(user_id, category)}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def wants(user, category):
    """Whether the user still receives this category. Transactional mail is always sent."""
    if not is_unsubscribable(category):
        return True
    if (user or {}).get("email_complained_at"):          # I-11.11: a spam complaint stops all of it
        return False
    if category == "marketing" and not (user or {}).get("subscribed_to_news"):
        return False
    return (user or {}).get("email_preferences", {}).get(category, True) is not False


def apply(db, user_id, category):
    """Turn the category off. Returns False when the user doesn't exist."""
    if db.users.find_one_and_update({"_id": user_id}, {"$set": {f"email_preferences.{category}": False}}) is None:
        return False
    if category == "marketing":
        from auth.consents import record_consent
        record_consent(user_id, "marketing", False, source="unsubscribe_link", db=db)
    return True
