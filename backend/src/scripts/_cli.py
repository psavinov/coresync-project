"""Shared bits of the role CLIs (plans/07 §7.7)."""
import getpass
import re
import logging
import socket

from util.users import normalize_email

log = logging.getLogger("coresync.security")


def cli_actor():
    try:
        user = getpass.getuser()
    except Exception:                         # no login name (some containers)
        user = "unknown"
    return f"cli:{user}@{socket.gethostname()}"


def find_user(db, email):
    """The account for a normalised email (case-insensitive fallback for old rows), or None."""
    email = normalize_email(email)
    if not email or "\x00" in email:
        return None
    return db.users.find_one({"email": email}) or db.users.find_one(
        {"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}})
