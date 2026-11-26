"""Password policy (plans/11 I-13.07): length, strength and a local breached-password list.

No external service is called. Strength comes from zxcvbn (open source, its own
dictionaries of common passwords, names and words). On top of that, a local
blocklist of SHA-1 hashes (`data/common_passwords.sha1`) rejects known leaked
passwords; rebuild or extend it with `scripts/build_password_blocklist.py`.
"""
import functools
import hashlib
import os

from flask import current_app, has_app_context

MIN_LENGTH = 8
MAX_BYTES = 72          # bcrypt's input limit
DEFAULT_MIN_SCORE = 2   # zxcvbn 0..4
BLOCKLIST_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "data", "common_passwords.sha1")

TOO_SHORT = f"Password must be at least {MIN_LENGTH} characters."
TOO_LONG = "Password is too long."
BREACHED = "This password has appeared in data breaches. Please choose a different one."
TOO_WEAK = "This password is too easy to guess. Try a longer phrase or mix in more words."

# Stable codes for the frontend (I-01.10).
PROBLEM_CODES = {TOO_SHORT: "PASSWORD_TOO_SHORT", TOO_LONG: "PASSWORD_TOO_LONG", BREACHED: "PASSWORD_BREACHED",
                 TOO_WEAK: "PASSWORD_TOO_WEAK"}


def problem_code(problem):
    return PROBLEM_CODES.get(problem, "PASSWORD_REJECTED")


@functools.lru_cache(maxsize=1)
def load_blocklist(path=BLOCKLIST_FILE):
    if not os.path.isfile(path):
        return frozenset()
    with open(path, encoding="ascii") as fh:
        return frozenset(line.strip() for line in fh if line.strip())


def sha1_hex(password):
    return hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest()  # HIBP k-anonymity range key


def is_breached(password):
    blocklist = load_blocklist()
    return sha1_hex(password) in blocklist or sha1_hex(password.lower()) in blocklist


def _min_score():
    if has_app_context():
        return int(current_app.config.get("password_min_score", DEFAULT_MIN_SCORE))
    return DEFAULT_MIN_SCORE


def password_problem(password, user_inputs=()):
    """None if acceptable, else a user-facing message. `user_inputs`: name, email… (penalised)."""
    if len(password) < MIN_LENGTH:
        return TOO_SHORT
    if len(password.encode("utf-8")) > MAX_BYTES:
        return TOO_LONG
    if is_breached(password):
        return BREACHED
    from zxcvbn import zxcvbn
    inputs = [str(v) for v in user_inputs if v]
    inputs += [part for v in inputs for part in str(v).replace("@", " ").replace(".", " ").split()]
    if zxcvbn(password[:MAX_BYTES], user_inputs=inputs)["score"] < _min_score():
        return TOO_WEAK
    return None
