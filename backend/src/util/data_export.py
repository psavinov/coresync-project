"""Download my data (I-05.10, GDPR Art. 15 and 20): one ZIP of JSON files with everything we hold about a user.

The collections come from the erasure registry (`util/account_deletion`), so anything that is deleted with an
account is also exported with it: a new user-owned collection only has to be added there.

* `account.json`: the `users` document without the password hash and other secrets;
* `<collection>.json`: every `OWNED_BY_USER_ID` collection (`user_id` = the user) and every `OWNED_BY_ID` one
  (`_id` = the user);
* `analytics_events.json`: product analytics events, found the same way erasure finds them (the HMAC actor for each
  salt still stored);
* `avatar.webp`: the stored profile picture, when the profile has one (SF-021);
* `README.txt`: what each file is.

Secrets are left out: password and refresh-token hashes, and the ids of e-mail links and remembered devices (they
are hashes of the secret in the link / cookie). Social data (I-06.24): `social_contacts`, `social_messages_sent`,
`social_invites_sent` from `social.retention.social_export` (live data only: purged messages are gone).
"""
import io
import json
import logging
import zipfile

from analytics.tracking import SALTS_COLLECTION, actor_for
from util.account_deletion import OWNED_BY_ID, OWNED_BY_USER_ID
from util.json_util import custom_json_util
from util.time_util import utcnow

log = logging.getLogger(__name__)

FORMAT_VERSION = 1
# Too big to build in a request: hand it to support (and, later, a background job) instead of timing out.
MAX_DOCUMENTS = 200_000
SECRET_FIELDS = {"password", "token", "keys", "current_hash", "previous_hash", "secret", "challenge"}   # + MFA secret: see _clean
SECRET_IDS = {"email_tokens", "login_devices", "calendar_feeds"}   # their `_id` is a hash of the secret itself

README = """CoreSync data export (format {version}), created {created} UTC for account {user_id}.

Every file is JSON (UTF-8). Dates are ISO 8601 in UTC unless noted; action start/end dates are your local time.

account.json             your account: name, e-mail, language, time zone, consents given at sign-up
profiles.json            your profile
values.json              your values
goals.json               your goals (with their minimum / target / stretch levels)
actions.json             your actions and their schedules
action_logs.json         your check-ins (done / skipped)
reports.json             saved report snapshots
notifications.json       your in-app inbox
analytics_events.json    product analytics events linked to you (only with analytics consent)
avatar.webp              your profile picture, when you uploaded one
social_*.json            community: your contacts (by handle), the messages and invites you sent
...                      one file per other collection that holds your data (sessions, consents, reminders, ...)

Left out on purpose: password and session secrets. Questions: info@coresync.me
"""


class ExportTooLarge(Exception):
    pass


def _clean(collection, doc):
    doc = {k: v for k, v in doc.items() if k not in SECRET_FIELDS and k != "mfa_pending"}
    if isinstance(doc.get("mfa"), dict):   # I-13.04: say whether MFA is on, never the secret or code hashes
        mfa = doc["mfa"]
        doc["mfa"] = {"enabled": bool(mfa.get("enabled")), "enrolled_at": mfa.get("enrolled_at"),
                      "recovery_codes_left": len(mfa.get("recovery") or [])}
    if collection in SECRET_IDS:
        doc.pop("_id", None)
    return doc


def collect(db, user_id):
    """{file name: [documents]} for one user. Raises ExportTooLarge above MAX_DOCUMENTS."""
    files = {}
    user = db.users.find_one({"_id": user_id}) or {}
    files["account"] = [_clean("users", user)] if user else []
    total = 0
    for name in OWNED_BY_USER_ID:
        total += db[name].count_documents({"user_id": user_id})
        if total > MAX_DOCUMENTS:
            raise ExportTooLarge(total)
        files[name] = [_clean(name, d) for d in db[name].find({"user_id": user_id}).sort("_id", 1)]
    for name in OWNED_BY_ID:
        files[name] = [_clean(name, d) for d in db[name].find({"_id": user_id})]
    actors = [actor_for(user_id, salt["secret"]) for salt in db[SALTS_COLLECTION].find({}, {"secret": 1})]
    files["analytics_events"] = list(db.events.find({"actor": {"$in": actors}}).sort("_id", 1)) if actors else []
    from social.retention import social_export
    files.update(social_export(db, user_id))
    return files


def _avatar_bytes(db, user_id):
    """The stored avatar image, or None (no picture, object gone, storage unreachable: the rest still exports)."""
    key = (db.profiles.find_one({"_id": user_id}, {"avatar_key": 1}) or {}).get("avatar_key")
    if not key:
        return None
    from storage import get_storage
    try:
        found = get_storage().get(key)
    except Exception:
        log.exception("Avatar not included in the data export")
        return None
    return found.data if found else None


def build_zip(db, user_id, now=None):
    """(file name, ZIP bytes) of the user's data."""
    now = now or utcnow()
    files = collect(db, user_id)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.txt", README.format(version=FORMAT_VERSION, created=now.strftime("%Y-%m-%d %H:%M"),
                                                     user_id=user_id))
        for name, docs in files.items():
            body = docs[0] if name == "account" and docs else docs
            archive.writestr(f"{name}.json", json.dumps(body, default=custom_json_util, ensure_ascii=False, indent=2))
        picture = _avatar_bytes(db, user_id)
        if picture:
            archive.writestr("avatar.webp", picture)
    return f"coresync-data-{now:%Y-%m-%d}.zip", buffer.getvalue()
