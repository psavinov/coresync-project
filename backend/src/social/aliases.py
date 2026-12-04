"""Per-pair aliases and k-anonymous locations for anonymous cards (I-06.07, plans/06 §6.2 "Privacy safeguards").

Aliases: `alias_key(viewer, candidate)` = dictionary lookup of HMAC-SHA256(salt, "viewer:candidate"), so the same
person has a different alias for every viewer (lists can't be joined to track someone) and the same alias for the
same viewer every time. The salt is HKDF(SECRET_KEY, "coresync social alias v1"); rotating SECRET_KEY reshuffles
aliases, which is harmless (invites store the alias they were sent with). 40 × 40 = 1600 aliases: within one
viewer's list the matching job passes `taken`, and a clash moves to the next attempt, so a list never shows the same
alias twice. Stored as "<adjective>.<animal>"; `render_alias(key, lang)` words it ("Curious Otter",
"Любопытная выдра", "Nutria curiosa").

Locations: a card shows the city only if the candidate allows it (`social.show.city`) *and* at least
K_ANONYMITY discoverable people share that city; otherwise just the country (city → country generalisation).
"""
import hashlib
import hmac

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from flask import current_app

from social.alias_words import ADJECTIVES, ANIMALS

K_ANONYMITY = 20
MAX_ATTEMPTS = 64
_ADJ = sorted(ADJECTIVES)
_ANIMALS = sorted(ANIMALS)
_INFO = b"coresync social alias v1"


def _salt():
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                info=_INFO).derive(current_app.config["secret_key"].encode())


def alias_key(viewer_id, candidate_id, taken=(), salt=None):
    if not viewer_id or not candidate_id or viewer_id == candidate_id:
        raise ValueError("an alias needs two different users")
    salt = salt or _salt()
    for attempt in range(MAX_ATTEMPTS):
        digest = hmac.new(salt, f"{viewer_id}:{candidate_id}:{attempt}".encode(), hashlib.sha256).digest()
        number = int.from_bytes(digest[:8], "big")
        key = f"{_ADJ[number % len(_ADJ)]}.{_ANIMALS[(number // len(_ADJ)) % len(_ANIMALS)]}"
        if key not in taken:
            return key
    return key                                    # 64 clashes in a list of ≤ 50 can't happen; never loop forever


def render_alias(key, lang="en"):
    adjective, _, animal = (key or "").partition(".")
    if adjective not in ADJECTIVES or animal not in ANIMALS:
        return None
    adj, noun = ADJECTIVES[adjective], ANIMALS[animal]
    if lang == "ru":
        form = {"m": adj[1], "f": adj[2], "n": adj[3]}[noun[2]]
        return f"{form.capitalize()} {noun[1]}"
    if lang == "es":
        form = adj[4] if noun[4] == "m" else adj[5]
        return f"{noun[3][0].upper()}{noun[3][1:]} {form}"
    return f"{adj[0]} {noun[0]}"


# --- k-anonymity --------------------------------------------------------------------------------------------------------

def discoverable_city_counts(db, city_ids):
    """{city_id: number of discoverable profiles} for the given cities, in one query."""
    ids = sorted({c for c in city_ids if c})
    if not ids:
        return {}
    rows = db.profiles.aggregate([
        {"$match": {"city_id": {"$in": ids}, "social.discoverable": True}},
        {"$group": {"_id": "$city_id", "n": {"$sum": 1}}},
    ])
    return {row["_id"]: row["n"] for row in rows}


def card_location(profile, city_counts, k=K_ANONYMITY):
    """`{"country", "city_id"}` as an anonymous card may show it."""
    country = profile.get("country")
    city_id = profile.get("city_id")
    allowed = ((profile.get("social") or {}).get("show") or {}).get("city", False)
    if city_id and allowed and city_counts.get(city_id, 0) >= k:
        return {"country": country, "city_id": city_id}
    return {"country": country, "city_id": None}
