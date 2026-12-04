"""`profiles`: personal and social data, split from `users` (plans/05 §5.3–5.4, plans/11 I-05.01).

`users` keeps auth and private account data (email, password hash, token
version, date of birth…). `profiles` (`_id` = user id) holds what may ever be
shown to others, so a profile endpoint can't leak an auth secret: this model
has no such fields and rejects unknown keys.

* `handle` is unique case-insensitively through `handle_lc` (set by the
  model, unique index from migration 0008); reserved words are refused.
* `social` defaults are all off / most private (plans/05 §5.7 step 4).
* `derived` is computed by a job (I-05.20), never written by users.
"""
import datetime
import random
import re
import unicodedata
from typing import Annotated, Literal, Optional

from pydantic import (AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints,
                      model_validator)

from util.time_util import utcnow

INTENTS = ("accountability_partner", "mentor", "mentee", "discussion", "local_meetups", "just_browsing")
LIFE_STAGES = ("student", "early_career", "established_career", "career_change", "parent_young_kids",
               "entrepreneur", "retired", "other")
INVITES_FROM = ("matches", "same_country", "nobody")
EMAIL_DIGEST = ("off", "daily", "weekly")
AGE_BRACKETS = ("under_18", "18-24", "25-34", "35-44", "45-54", "55-64", "65+")

HANDLE_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9_-]{0,18}[A-Za-z0-9])?$")
RESERVED_HANDLES = frozenset({
    "admin", "administrator", "root", "system", "support", "help", "helpdesk", "staff", "moderator", "mod",
    "coresync", "official", "team", "security", "abuse", "postmaster", "noreply", "no-reply", "api", "www",
    "mail", "me", "you", "null", "undefined", "anonymous", "everyone", "settings", "profile", "login",
    "signup", "logout", "billing", "privacy", "terms",
})


def _check_handle(value):
    if not HANDLE_PATTERN.match(value):
        raise ValueError("handle must be 1-20 letters, digits, '-' or '_', starting and ending with a letter or digit")
    if value.lower() in RESERVED_HANDLES:
        raise ValueError("this handle is reserved")
    return value


def _unique(items):
    if len(set(items)) != len(items):
        raise ValueError("duplicate items")
    return items


def _upper(value):
    return value.upper() if isinstance(value, str) else value


def _lower(value):
    return value.lower() if isinstance(value, str) else value


DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Handle = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20), AfterValidator(_check_handle)]
LanguageCode = Annotated[str, BeforeValidator(_lower), StringConstraints(pattern=r"^[a-z]{2,3}$")]
CountryCode = Annotated[str, BeforeValidator(_upper), StringConstraints(pattern=r"^[A-Z]{2}$")]
CityId = Annotated[str, StringConstraints(pattern=r"^[0-9]{1,12}$")]          # GeoNames id (I-05.15)
Key = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]{0,99}$")]  # template / category keys
Intent = Literal[INTENTS]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ShowFlags(_Strict):
    """What anonymous cards and contacts may see (plans/05 §5.3)."""
    values: bool = True
    goals_categories: bool = True
    life_stage: bool = True
    city: bool = False
    age_bracket: bool = False
    bio: bool = True


class ConsentState(_Strict):
    granted: bool = False
    at: Optional[datetime.datetime] = None
    version: Optional[Annotated[str, StringConstraints(max_length=20)]] = None


class SocialPrefs(_Strict):
    discoverable: bool = False
    invites_from: Literal[INVITES_FROM] = "matches"
    show: ShowFlags = Field(default_factory=ShowFlags)
    consent_matching_values: ConsentState = Field(default_factory=ConsentState)
    safety_tips_seen: bool = False          # I-06.23: the Community safety panel was dismissed (shown once per user)

    @model_validator(mode="after")
    def _discoverable_needs_consent(self):
        if self.discoverable and not self.consent_matching_values.granted:
            raise ValueError("discoverable requires consent to matching on values")
        return self


class NotifyPrefs(_Strict):
    invites: bool = True
    messages: bool = True
    email_digest: Literal[EMAIL_DIGEST] = "weekly"


class Derived(_Strict):
    """Recomputed by the derived-signals job (I-05.20); never user-editable."""
    top_values: Annotated[list[Key], Field(max_length=5)] = Field(default_factory=list)
    focus_areas: Annotated[list[Key], Field(max_length=10)] = Field(default_factory=list)
    age_bracket: Optional[Literal[AGE_BRACKETS]] = None
    streak_days: int = Field(default=0, ge=0)
    goals_achieved: int = Field(default=0, ge=0)


class Profile(_Strict):
    id: str = Field(alias="_id", min_length=1, max_length=64)    # = users._id
    display_name: DisplayName
    handle: Handle
    handle_lc: Optional[str] = None                              # always recomputed from handle
    handle_changed_at: Optional[datetime.datetime] = None        # 1 change per 30 days (I-05.04)
    avatar_key: Optional[Annotated[str, StringConstraints(max_length=200)]] = None
    bio: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]] = None
    pronouns: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)]] = None
    intents: Annotated[list[Intent], Field(max_length=len(INTENTS)), AfterValidator(_unique)] = Field(default_factory=list)
    life_stage: Optional[Literal[LIFE_STAGES]] = None
    languages: Annotated[list[LanguageCode], Field(max_length=10), AfterValidator(_unique)] = Field(default_factory=list)
    country: Optional[CountryCode] = None
    city_id: Optional[CityId] = None
    focus_areas_override: Annotated[list[Key], Field(max_length=10), AfterValidator(_unique)] = Field(default_factory=list)
    social: SocialPrefs = Field(default_factory=SocialPrefs)
    notify: NotifyPrefs = Field(default_factory=NotifyPrefs)
    derived: Derived = Field(default_factory=Derived)
    derived_at: Optional[datetime.datetime] = None        # I-05.20: last recompute (server-owned)
    derived_due_at: Optional[datetime.datetime] = None    # I-05.20: debounced recompute pending (server-owned)
    matching_due_at: Optional[datetime.datetime] = None   # I-06.08: match list recompute pending (server-owned)
    matched_at: Optional[datetime.datetime] = None        # I-06.08: last match list recompute (server-owned)
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _set_handle_lc(self):
        self.handle_lc = self.handle.lower()
        return self

    def to_bson(self):
        """Document for `profiles` (with `_id`)."""
        return self.model_dump(by_alias=True)


# --- helpers ---------------------------------------------------------------------------

def age_bracket(date_of_birth, today=None):
    """Derived bracket from a date of birth (exact DOB is never shown)."""
    if date_of_birth is None:
        return None
    today = today or datetime.date.today()
    dob = date_of_birth.date() if isinstance(date_of_birth, datetime.datetime) else date_of_birth
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 18:
        return "under_18"
    for bracket in AGE_BRACKETS[1:-1]:
        low, high = (int(x) for x in bracket.split("-"))
        if low <= age <= high:
            return bracket
    return "65+"


def slugify(text):
    ascii_text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def provisional_handle(name, rng=random):
    """`ada-lovelace-4821`: a unique-ish handle the user can change (plans/05 §5.7 step 2).
    Callers retry with a new one on a duplicate-key error."""
    base = slugify(name)[:15].strip("-") or "member"
    if base in RESERVED_HANDLES:
        base = "member"
    return f"{base}-{rng.randint(1000, 9999)}"


# --- PATCH body (I-05.04): only user-editable fields; unknown keys are a validation error -----------------------

class ShowPatch(_Strict):
    values: Optional[bool] = None
    goals_categories: Optional[bool] = None
    life_stage: Optional[bool] = None
    city: Optional[bool] = None
    age_bracket: Optional[bool] = None
    bio: Optional[bool] = None


class SocialPatch(_Strict):
    discoverable: Optional[bool] = None
    invites_from: Optional[Literal[INVITES_FROM]] = None
    show: Optional[ShowPatch] = None
    safety_tips_seen: Optional[bool] = None


class NotifyPatch(_Strict):
    invites: Optional[bool] = None
    messages: Optional[bool] = None
    email_digest: Optional[Literal[EMAIL_DIGEST]] = None


class ProfilePatch(_Strict):
    """`derived`, consent and the handle bookkeeping are never client-writable."""
    display_name: Optional[DisplayName] = None
    handle: Optional[Handle] = None
    bio: Optional[str] = None
    pronouns: Optional[str] = None
    intents: Optional[list[Intent]] = None
    life_stage: Optional[Literal[LIFE_STAGES]] = None
    languages: Optional[list[LanguageCode]] = None
    country: Optional[CountryCode] = None
    city_id: Optional[CityId] = None
    focus_areas_override: Optional[list[Key]] = None
    social: Optional[SocialPatch] = None
    notify: Optional[NotifyPatch] = None
