"""Age gate (I-13.11, plans/13 §13.1): 16+ to use the app (EU / Spanish consent age for consent-based
processing), 18+ for social features (plans/05 §5.3). Ages are whole years on the given day; a birthday counts
from its own date (born 2008-05-10 → 16 on 2024-05-10). Feb 29 birthdays count from Mar 1 in other years."""
import datetime as dt

MIN_APP_AGE = 16
MIN_SOCIAL_AGE = 18


def _day(value):
    if value is None:
        return None
    return value.date() if isinstance(value, dt.datetime) else value


def age_on(date_of_birth, today):
    dob = _day(date_of_birth)
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def may_use_app(date_of_birth, today):
    dob = _day(date_of_birth)
    return dob is not None and dob <= today and age_on(dob, today) >= MIN_APP_AGE


def may_use_social(user, today):
    """Social features need a date of birth on file showing 18+."""
    dob = _day((user or {}).get("date_of_birth"))
    return dob is not None and age_on(dob, today) >= MIN_SOCIAL_AGE


def age_range_for(date_of_birth, today):
    """The `users.age_range` bucket (db.model.types.AGE_RANGES) for a date of birth, or None without one (B-008)."""
    dob = _day(date_of_birth)
    if dob is None:
        return None
    age = age_on(dob, today)
    for high, label in ((17, "0-17"), (24, "18-24"), (34, "25-34"), (44, "35-44"), (54, "45-54"), (64, "55-64")):
        if age <= high:
            return label
    return "65+"
