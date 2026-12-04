"""Who may use social features (I-06.04, plans/06 §6.6 "real users, not bots"; hard filters in §6.2).

`social_eligibility(db, user_id)` → `Eligibility(eligible, reasons)`; each reason is `{"code", "params"}` with a
specific code, in this order:

    SOCIAL_AGE_RESTRICTED     no date of birth on file, or under 18 (I-13.11)
    EMAIL_NOT_VERIFIED        the address hasn't been confirmed
    ACCOUNT_TOO_NEW           created less than MIN_ACCOUNT_DAYS ago      params: days, available_at
    TOO_FEW_VALUES            fewer than MIN_VALUES active values           params: have, need
    MATCHING_CONSENT_MISSING  no matching consent (plans/05 §5.7)
    SOCIAL_SUSPENDED          social features suspended by moderation      params: until (None = indefinite)

Used by opt-in (`PATCH /users/<id>/profile` turning `discoverable` on), and to be used by matching (both sides) and
invites (sender and recipient). The SPA asks `GET /users/<id>/social/eligibility` to explain what's missing.
Moderation sets `users.social_suspended_until` (a date, or `datetime.max` for an indefinite suspension).
"""
import datetime as dt
from dataclasses import dataclass, field

from util.age import MIN_SOCIAL_AGE, may_use_social
from util.time_util import utcnow

MIN_ACCOUNT_DAYS = 7
MIN_VALUES = 3
CODES = ("SOCIAL_AGE_RESTRICTED", "EMAIL_NOT_VERIFIED", "ACCOUNT_TOO_NEW", "TOO_FEW_VALUES",
         "MATCHING_CONSENT_MISSING", "SOCIAL_SUSPENDED")
MESSAGES = {
    "SOCIAL_AGE_RESTRICTED": "Community features are for people aged 18 and over.",
    "EMAIL_NOT_VERIFIED": "Confirm your email address first.",
    "ACCOUNT_TOO_NEW": "Community features open a week after you join.",
    "TOO_FEW_VALUES": "Add at least three values first.",
    "MATCHING_CONSENT_MISSING": "Allow matching on your values first.",
    "SOCIAL_SUSPENDED": "Community features are suspended for your account.",
}


@dataclass
class Eligibility:
    eligible: bool
    reasons: list = field(default_factory=list)

    @property
    def codes(self):
        return [r["code"] for r in self.reasons]

    def to_json(self):
        return {"eligible": self.eligible, "reasons": self.reasons}


def _reason(code, **params):
    return {"code": code, "message": MESSAGES[code], "params": params}


def check(user, profile, active_values, now=None):
    """Pure check over already-loaded documents (the matching job checks many users at once)."""
    now = now or utcnow()
    reasons = []
    if not may_use_social(user, now.date()):
        reasons.append(_reason("SOCIAL_AGE_RESTRICTED", min_age=MIN_SOCIAL_AGE))
    if not (user or {}).get("email_verified"):
        reasons.append(_reason("EMAIL_NOT_VERIFIED"))
    created = (user or {}).get("create_date")
    available_at = created + dt.timedelta(days=MIN_ACCOUNT_DAYS) if created else None
    if available_at is None or available_at > now:
        reasons.append(_reason("ACCOUNT_TOO_NEW", days=MIN_ACCOUNT_DAYS,
                               available_at=available_at.isoformat(timespec="seconds") if available_at else None))
    if active_values < MIN_VALUES:
        reasons.append(_reason("TOO_FEW_VALUES", have=active_values, need=MIN_VALUES))
    consent = (((profile or {}).get("social") or {}).get("consent_matching_values") or {})
    if not consent.get("granted"):
        reasons.append(_reason("MATCHING_CONSENT_MISSING"))
    until = (user or {}).get("social_suspended_until")
    if until and until > now:
        reasons.append(_reason("SOCIAL_SUSPENDED", until=None if until.year >= 9999 else until.isoformat()))
    return Eligibility(not reasons, reasons)


def social_eligibility(db, user_id, now=None, profile=None):
    user = db.users.find_one({"_id": user_id}, {"date_of_birth": 1, "email_verified": 1, "create_date": 1,
                                                "social_suspended_until": 1})
    if profile is None:
        profile = db.profiles.find_one({"_id": user_id}, {"social": 1})
    active_values = db["values"].count_documents({"user_id": user_id, "archived_at": None})
    return check(user, profile, active_values, now)


def is_social_eligible(db, user_id, now=None):
    return social_eligibility(db, user_id, now).eligible
