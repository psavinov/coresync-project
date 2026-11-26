"""Creating profiles for users (I-05.03): the migration back-fills them, sign-up creates one per new user.

Defaults are the most private ones (plans/05 §5.7): not discoverable, no matching consent, city and age bracket
hidden. The handle is provisional (`ada-lovelace-4821`) and can be changed once in Settings (I-05.04).
`location` free text only fills `country` when it ends with an unambiguous country; the city stays empty and is
asked on the first Social setup (the GeoNames picker is I-05.15).
"""
import random

from pymongo.errors import DuplicateKeyError

from db.model.profile import Profile, age_bracket, provisional_handle

COLLECTION = "profiles"
HANDLE_ATTEMPTS = 20

# Exact names (EN / ES / RU, lower-case) and ISO codes; anything else is not "confident" and is left empty.
COUNTRIES = {
    "ES": ("spain", "españa", "испания"), "GB": ("united kingdom", "uk", "great britain", "england", "reino unido",
                                                 "великобритания"),
    "US": ("united states", "usa", "united states of america", "estados unidos", "сша"),
    "DE": ("germany", "alemania", "германия"), "FR": ("france", "francia", "франция"),
    "IT": ("italy", "italia", "италия"), "PT": ("portugal", "португалия"), "NL": ("netherlands", "países bajos",
                                                                              "нидерланды"),
    "RU": ("russia", "rusia", "россия"), "UA": ("ukraine", "ucrania", "украина"), "PL": ("poland", "polonia", "польша"),
    "MX": ("mexico", "méxico", "мексика"), "AR": ("argentina", "аргентина"), "CO": ("colombia", "колумбия"),
    "CL": ("chile", "чили"), "PE": ("peru", "perú", "перу"), "CA": ("canada", "canadá", "канада"),
    "AU": ("australia", "австралия"), "IE": ("ireland", "irlanda", "ирландия"), "KZ": ("kazakhstan", "kazajistán",
                                                                                     "казахстан"),
    "GE": ("georgia", "грузия"), "AM": ("armenia", "армения"), "RS": ("serbia", "сербия"),
    "TR": ("turkey", "türkiye", "turquía", "турция"), "IL": ("israel", "израиль"), "CY": ("cyprus", "chipre", "кипр"),
}
NAME_TO_CODE = {name: code for code, names in COUNTRIES.items() for name in names}


def country_from_location(location):
    """ISO code when the last comma-separated part names a country exactly; otherwise None."""
    if not isinstance(location, str) or not location.strip():
        return None
    last = location.split(",")[-1].strip()
    if len(last) == 2 and last.upper() in COUNTRIES:
        return last.upper()
    return NAME_TO_CODE.get(last.lower())


def build_profile(user, handle, now=None):
    doc = {"_id": user["_id"], "display_name": (user.get("name") or "").strip()[:40] or "Member", "handle": handle,
           "country": country_from_location(user.get("location"))}
    if now is not None:
        doc.update(created_at=now, updated_at=now)
    profile = Profile(**doc).to_bson()
    profile["derived"]["age_bracket"] = age_bracket(user.get("date_of_birth"))
    return profile


def ensure_profile(db, user, rng=random, now=None):
    """Create the user's profile unless it exists. Returns (profile, created)."""
    existing = db[COLLECTION].find_one({"_id": user["_id"]})
    if existing:
        return existing, False
    for _ in range(HANDLE_ATTEMPTS):
        profile = build_profile(user, provisional_handle(user.get("name"), rng), now)
        try:
            db[COLLECTION].insert_one(profile)
            return profile, True
        except DuplicateKeyError:
            existing = db[COLLECTION].find_one({"_id": user["_id"]})
            if existing:                                  # created concurrently
                return existing, False
    raise RuntimeError(f"could not find a free handle for user {user['_id']}")
