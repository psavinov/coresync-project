"""Password policy (plans/11 I-13.07): length, strength and a local breached-password list.

No external service is called. Strength comes from zxcvbn (open source, its own
dictionaries of common passwords, names and words). On top of that, a local
blocklist of SHA-1 hashes (`data/common_passwords.sha1`) rejects known leaked
passwords; rebuild or extend it with `scripts/build_password_blocklist.py`.

Hashing (B-023): bcrypt reads only 72 bytes (36 Cyrillic letters), so new hashes are
`sha256$` + bcrypt(base64(HMAC-SHA-256(key=bcrypt salt, password))): any length in any script, and the salt-keyed
HMAC means a plain SHA-256 of the password leaked elsewhere can't be "shucked" against our hashes. Hashes from before
B-023 (plain `$2b$…`) still verify and are replaced on the next successful login (`needs_rehash`). Length is capped
at MAX_LENGTH characters only to bound the work per request.
"""
import base64
import functools
import hashlib
import hmac
import os
import re

import bcrypt

from flask import current_app, has_app_context

MIN_LENGTH = 8
MAX_LENGTH = 256        # characters, any script (B-023); bcrypt's 72-byte limit no longer applies
LEGACY_MAX_BYTES = 72   # what pre-B-023 bcrypt hashes could have seen
ZXCVBN_MAX = 100        # zxcvbn is slow on long inputs; a long tail adds no guessing advantage
HASH_PREFIX = "sha256$"
DEFAULT_MIN_SCORE = 2   # zxcvbn 0..4
BLOCKLIST_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "data", "common_passwords.sha1")

TOO_SHORT = f"Password must be at least {MIN_LENGTH} characters."
TOO_LONG = "Password is too long."
BREACHED = "This password has appeared in data breaches. Please choose a different one."
TOO_WEAK = "This password is too easy to guess. Try a longer phrase or mix in more words."

# Context-specific words (B-026, ASVS V6.1.2 / V6.2.11): the product's name and vocabulary in every UI language.
# zxcvbn gets them with the user's name and email for every check, and a password made only of these words plus
# digits/symbols (e.g. `Coresync2026!`, `c0reSync`, `values+goals`) is refused as too weak. Extend when the product
# gains a new name or core concept; keep entries lowercase, letters only.
CONTEXT_WORDS = (
    "coresync", "core", "sync", "vgf",
    "value", "values", "goal", "goals", "action", "actions", "habit", "habits", "target", "targets",
    "checkin", "balance", "focus", "today", "report", "review", "password", "login",
    "ценность", "ценности", "цель", "цели", "действие", "действия", "привычка", "привычки", "баланс", "отчет",
    "отчёт", "пароль",
    "valor", "valores", "meta", "metas", "objetivo", "objetivos", "accion", "acción", "acciones", "habito", "hábito",
    "habitos", "hábitos", "equilibrio", "informe", "contraseña",
)
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i"})
_NON_LETTERS = re.compile(r"[\W\d_]+")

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


def _segments_into(text, words):
    """True if `text` is a concatenation of one or more `words`."""
    reachable = [True] + [False] * len(text)
    for end in range(1, len(text) + 1):
        reachable[end] = any(reachable[end - len(w)] and text.endswith(w, 0, end) for w in words if len(w) <= end)
    return reachable[-1]


def only_context_words(password, extra_words=()):
    """`Coresync2026!`-style passwords: nothing but context words once digits, symbols and l33t are stripped."""
    words = {w for w in CONTEXT_WORDS if w} | {w.lower() for w in extra_words if len(w) >= 3}
    lowered = password.lower()
    for candidate in (_NON_LETTERS.sub("", lowered), _NON_LETTERS.sub("", lowered.translate(_LEET))):
        if len(candidate) >= 4 and _segments_into(candidate, words):
            return True
    return False


def password_problem(password, user_inputs=()):
    """None if acceptable, else a user-facing message. `user_inputs`: name, email… (penalised)."""
    if len(password) < MIN_LENGTH:
        return TOO_SHORT
    if len(password) > MAX_LENGTH:
        return TOO_LONG
    if is_breached(password):
        return BREACHED
    from zxcvbn import zxcvbn
    inputs = [str(v) for v in user_inputs if v]
    inputs += [part for v in inputs for part in str(v).replace("@", " ").replace(".", " ").split()]
    if only_context_words(password, inputs):
        return TOO_WEAK
    if zxcvbn(password[:ZXCVBN_MAX], user_inputs=inputs + list(CONTEXT_WORDS))["score"] < _min_score():
        return TOO_WEAK
    return None


def _prehash(password, salt):
    digest = hmac.new(salt, password.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(digest)            # 44 bytes, no NUL


def hash_password(password, rounds=None):
    """A storable hash for `password` (B-023 format)."""
    salt = bcrypt.gensalt(rounds) if rounds else bcrypt.gensalt()
    return HASH_PREFIX + bcrypt.hashpw(_prehash(password, salt), salt).decode("ascii")


def verify_password(password, stored):
    """True if `password` matches `stored` (current or pre-B-023 format). Never raises on bad input."""
    if not isinstance(password, str) or not isinstance(stored, str) or not stored:
        return False
    try:
        if stored.startswith(HASH_PREFIX):
            inner = stored[len(HASH_PREFIX):].encode("ascii")
            return bcrypt.checkpw(_prehash(password, inner[:29]), inner)
        return bcrypt.checkpw(password.encode("utf-8")[:LEGACY_MAX_BYTES], stored.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return False


def needs_rehash(stored):
    return isinstance(stored, str) and bool(stored) and not stored.startswith(HASH_PREFIX)
