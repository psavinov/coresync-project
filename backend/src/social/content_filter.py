"""Content filters for invites and messages (I-06.10, plans/06 §6.6), EN/RU/ES.

`check_text(text, kind, first_messages=False)` → `FilterResult(action, reasons)`, action "allow" | "warn" | "block":

| finding                       | invite | first messages (warned) | later messages |
|-------------------------------|--------|-------------------------|----------------|
| slur (`content_lists/*.txt`)  | block  | block                   | block          |
| profanity                     | block  | allow                   | allow          |
| link (URL, domain, t.me/…)    | block  | warn                    | allow          |
| email address                 | block  | warn                    | allow          |
| phone number (7–15 digits)    | block  | warn                    | allow          |
| contact handle (@name)        | block  | allow                   | allow          |

"First messages" = the sender's first FIRST_MESSAGES messages in a conversation (the chat decides). A warning
asks the sender to confirm; the recipient sees links as plain text either way (§6.5: no auto-linking).

`spam_check(db, sender, text, recipient)` blocks the same text (normalised, so case, spacing and punctuation don't
help) sent to SPAM_RECIPIENTS different people within SPAM_WINDOW; `record_sent` remembers what was sent
(`content_fingerprints`, hashed text only, TTL 7 days, erased with the account).

Matching is designed against the Scunthorpe problem: whole-word or word-start matches only (Russian stems also after
a known prefix), on text normalised the same way as the lists (see content_lists/README.md).
"""
import datetime as dt
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from util.time_util import utcnow

LISTS_DIR = Path(__file__).with_name("content_lists")
LANGUAGES = ("en", "ru", "es")
FIRST_MESSAGES = 3
SPAM_RECIPIENTS = 5
SPAM_WINDOW = dt.timedelta(hours=24)
FINGERPRINTS = "content_fingerprints"
RU_PREFIXES = ("", "на", "за", "по", "от", "вы", "до", "раз", "рас", "при", "у", "съ", "об", "недо", "пере", "под", "о")

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
LATIN_TO_CYRILLIC = str.maketrans({"a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х", "y": "у", "k": "к",
                                   "m": "м", "t": "т", "h": "н", "b": "в", "u": "и",
                                   "z": "з"})
_CYRILLIC = re.compile(r"[а-я]")
_WORD = re.compile(r"[^\W_]+", re.UNICODE)

URL_RE = re.compile(
    r"(?i)\b(?:https?://|www\.|t\.me/|wa\.me/)\S+|"
    r"\b[a-z0-9-]{2,}\.(?:com|net|org|info|biz|io|me|co|ly|app|site|online|top|club|shop|xyz|link|ru|es|su|рф)\b")
EMAIL_RE = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
PHONE_RE = re.compile(r"(?<![\w])\+?\d(?:[\s().-]*\d){6,14}(?![\w])")
HANDLE_RE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{4,}\b")


@dataclass(frozen=True)
class FilterResult:
    action: str = "allow"
    reasons: tuple = field(default_factory=tuple)

    @property
    def blocked(self):
        return self.action == "block"

    def to_json(self):
        return {"action": self.action, "reasons": list(self.reasons)}


# --- normalisation ---------------------------------------------------------------------------------------------------

def _collapse(word):
    """Runs of 3+ of the same letter → one ("fuuuck" → "fuck"); doubles stay, so "coon" doesn't become "con"."""
    return re.sub(r"(.)\1{2,}", r"\1", word)


def _fold_word(word):
    word = word.translate(LEET)
    if _CYRILLIC.search(word):                    # a Russian word written with some Latin look-alikes
        word = word.translate(LATIN_TO_CYRILLIC)
    return _collapse(word)


def normalise(text):
    """Lower-case words with the list rules applied; letters spaced out ("f u c k", "f.u.c.k") are joined."""
    text = (text or "").casefold().replace("ñ", "\0")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).replace("\0", "ñ").replace("ё", "е")
    raw = re.findall(r"[^\s.,;:!?¡¿\"'()\[\]{}*_/\\|-]+", text)
    words, run = [], []
    for token in raw + [""]:
        if len(token) == 1 and token.isalpha():
            run.append(token)
            continue
        if len(run) >= 3:
            words.append("".join(run))
        else:
            words.extend(run)
        run = []
        if token:
            words.append(token)
    return [w for w in (_fold_word(w) for w in words) if w]


# --- word lists ------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def word_lists():
    """{"word": {term: severity}, "stem": [(stem, severity, lang)]}."""
    words, stems = {}, []
    for lang in LANGUAGES:
        for line in (LISTS_DIR / f"{lang}.txt").read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            severity, mode, term = line.split(None, 2)
            term = _fold_word(normalise(term)[0]) if normalise(term) else term
            if mode == "word":
                words[term] = severity
            else:
                stems.append((term, severity, lang))
    return {"word": words, "stem": stems}


def find_bad_words(text):
    """{(severity, term)} found in `text`."""
    lists = word_lists()
    found = set()
    for word in normalise(text):
        if word in lists["word"]:
            found.add((lists["word"][word], word))
        for stem, severity, lang in lists["stem"]:
            prefixes = RU_PREFIXES if lang == "ru" else ("",)
            if any(word.startswith(prefix + stem) for prefix in prefixes):
                found.add((severity, stem))
    return found


# --- checks ----------------------------------------------------------------------------------------------------------

def contact_findings(text):
    text = text or ""
    found = []
    without_emails = EMAIL_RE.sub(" ", text)
    if EMAIL_RE.search(text):
        found.append("EMAIL")
    if URL_RE.search(without_emails):
        found.append("LINK")
    if PHONE_RE.search(without_emails):
        found.append("PHONE")
    if HANDLE_RE.search(without_emails):
        found.append("CONTACT_HANDLE")
    return found


def check_text(text, kind="invite", first_messages=False):
    if kind not in ("invite", "message"):
        raise ValueError(f"unknown kind {kind!r}")
    severities = {severity for severity, _ in find_bad_words(text)}
    contacts = contact_findings(text)
    block, warn = [], []
    if "slur" in severities:
        block.append("SLUR")
    if kind == "invite":
        if "profanity" in severities:
            block.append("PROFANITY")
        block.extend(contacts)
    elif first_messages:
        warn.extend(c for c in contacts if c != "CONTACT_HANDLE")
    if block:
        return FilterResult("block", tuple(block))
    if warn:
        return FilterResult("warn", tuple(warn))
    return FilterResult()


def fingerprint(text):
    """Keyed (I-13.19): a database dump must not let anyone confirm what a message said by hashing guesses."""
    from util.field_crypto import chat_keyring
    return chat_keyring().mac(" ".join(normalise(text)))


def spam_check(db, sender_id, text, recipient_id, now=None):
    """Blocks the same text going to SPAM_RECIPIENTS different people within SPAM_WINDOW (this one included)."""
    now = now or utcnow()
    others = db[FINGERPRINTS].distinct("recipient", {"user_id": sender_id, "hash": fingerprint(text),
                                                    "at": {"$gte": now - SPAM_WINDOW}, "recipient": {"$ne": recipient_id}})
    if len(others) + 1 >= SPAM_RECIPIENTS:
        return FilterResult("block", ("SPAM",))
    return FilterResult()


def record_sent(db, sender_id, text, recipient_id, now=None):
    db[FINGERPRINTS].insert_one({"user_id": sender_id, "hash": fingerprint(text), "recipient": recipient_id,
                                 "at": now or utcnow()})
