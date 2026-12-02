"""User lookup helpers (BE-15: case-insensitive, normalised emails)."""
import re

from db.connection import get_db


def normalize_email(email):
    return email.strip().lower() if isinstance(email, str) else email


def find_user_by_email(email):
    """Exact match on the normalised email, falling back to a case-insensitive
    match for accounts stored before emails were normalised."""
    email = normalize_email(email)
    # Only strings can be addresses; a NUL byte can't be in a Mongo regex (ZAP found both as 500s on /auth/forgot).
    if not email or not isinstance(email, str) or "\x00" in email:
        return None
    users = get_db().users
    return users.find_one({"email": email}) or users.find_one(
        {"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}})
