"""Invite-only sign-up for the private beta (BR-19).

`SIGNUP_INVITE_CODES="FAMILY:20,FRIENDS:30"` closes sign-up to people without a code: each code admits up to its
limit of new accounts (case-insensitive). Unset or empty = open sign-up. Usage is counted atomically in
`signup_invites` ({_id: code, used: n}); the code an account used is kept on the user (`invite_code`) to tell the
waves apart. Changing a limit is a redeploy; a code that's removed stops admitting at once.
"""
import re

from pymongo.errors import DuplicateKeyError

COLLECTION = "signup_invites"
_ENTRY = re.compile(r"^([A-Za-z0-9_-]{4,40}):(\d{1,6})$")


class InviteCodesError(ValueError):
    pass


def parse_codes(raw):
    """`"A:10, B:5"` → {"A": 10, "B": 5}. Raises InviteCodesError on a malformed entry."""
    codes = {}
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        match = _ENTRY.match(part)
        if not match:
            raise InviteCodesError(f"SIGNUP_INVITE_CODES: {part!r} is not CODE:LIMIT (4-40 letters, digits, - or _)")
        codes[match.group(1).upper()] = int(match.group(2))
    return codes


def required(config):
    return bool(parse_codes(config.get("signup_invite_codes")))


def claim(db, config, code):
    """Use one place of `code`. Returns the normalised code, or None when it's unknown or used up."""
    codes = parse_codes(config.get("signup_invite_codes"))
    code = (code or "").strip().upper() if isinstance(code, str) else ""
    limit = codes.get(code)
    if not limit:
        return None
    try:
        result = db[COLLECTION].update_one({"_id": code, "used": {"$lt": limit}}, {"$inc": {"used": 1}}, upsert=True)
    except DuplicateKeyError:   # the code exists and is used up: the upsert tried to insert it again
        return None
    return code if result.modified_count or result.upserted_id else None


def release(db, code):
    """Give the place back when the account wasn't created after all."""
    if code:
        db[COLLECTION].update_one({"_id": code, "used": {"$gt": 0}}, {"$inc": {"used": -1}})


def usage(db, config):
    """{code: {"limit", "used"}} for the admin and the beta report."""
    used = {d["_id"]: d.get("used", 0) for d in db[COLLECTION].find()}
    return {code: {"limit": limit, "used": used.get(code, 0)} for code, limit in parse_codes(config.get("signup_invite_codes")).items()}
