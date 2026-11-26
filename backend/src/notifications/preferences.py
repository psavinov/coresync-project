"""Notification preferences (I-08.05, plans/08 §8.4): per type × channel, quiet hours, morning summary time.

    notification_preferences {_id: user_id, types: {<type>: {in_app, push, email}}, quiet_hours: {start, end} | null,
                              morning_summary: "HH:MM" | null, updated_at}

Missing values fall back to DEFAULTS, so a new notification type works without a migration. Security alerts are
always delivered in the app and by email at once (account safety), so those two switches can't be changed.
`allows()` and `in_quiet_hours()` are what the delivery router (I-11.07) asks.
"""
import datetime as dt
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from notifications.model import TYPES
from util.time_util import utcnow

COLLECTION = "notification_preferences"
CHANNELS = ("in_app", "push", "email")
EMAIL_MODES = ("off", "instant", "daily", "weekly")
LOCKED = {("security.alert", "in_app"), ("security.alert", "email")}
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
PUSH_BY_DEFAULT = {"reminder.due", "invite.received", "message.received", "security.alert"}


def _default(type_):
    return {"in_app": True, "push": type_ in PUSH_BY_DEFAULT, "email": "instant" if type_ == "security.alert" else "off"}


DEFAULTS = {"types": {t: _default(t) for t in TYPES}, "quiet_hours": None, "morning_summary": None}


def _hhmm(value):
    if value is not None and not HHMM.match(value):
        raise ValueError("use 24-hour HH:MM")
    return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChannelPatch(_Strict):
    in_app: Optional[bool] = None
    push: Optional[bool] = None
    email: Optional[Literal[EMAIL_MODES]] = None


class QuietHours(_Strict):
    start: str
    end: str

    @field_validator("start", "end")
    @classmethod
    def _time(cls, value):
        return _hhmm(value)

    @model_validator(mode="after")
    def _not_empty(self):
        if self.start == self.end:
            raise ValueError("quiet hours must start and end at different times")
        return self


class PreferencesPatch(_Strict):
    types: Optional[dict[Literal[TYPES], ChannelPatch]] = None
    quiet_hours: Optional[QuietHours] = None
    morning_summary: Optional[str] = None

    @field_validator("morning_summary")
    @classmethod
    def _summary_time(cls, value):
        return _hhmm(value)

    @model_validator(mode="after")
    def _locked(self):
        for type_, channels in (self.types or {}).items():
            for channel in channels.model_fields_set:
                if (type_, channel) in LOCKED:
                    raise ValueError(f"{type_} {channel} notifications can't be turned off")
        return self


def _field(type_):
    """Storage key: type names contain dots, which Mongo would read as nested paths."""
    return type_.replace(".", "_")


def get(db, user_id):
    stored = db[COLLECTION].find_one({"_id": user_id}) or {}
    types = {t: {**_default(t), **(stored.get("types") or {}).get(_field(t), {})} for t in TYPES}
    return {"types": types, "quiet_hours": stored.get("quiet_hours"), "morning_summary": stored.get("morning_summary")}


def update(db, user_id, body, now=None):
    patch = PreferencesPatch(**body)
    sets = {"updated_at": now or utcnow()}
    for type_, channels in (patch.types or {}).items():
        for channel, value in channels.model_dump(exclude_unset=True).items():
            sets[f"types.{_field(type_)}.{channel}"] = value
    fields = patch.model_fields_set
    if "quiet_hours" in fields:
        sets["quiet_hours"] = patch.quiet_hours.model_dump() if patch.quiet_hours else None
    if "morning_summary" in fields:
        sets["morning_summary"] = patch.morning_summary
    db[COLLECTION].update_one({"_id": user_id}, {"$set": sets}, upsert=True)
    return get(db, user_id)


def allows(prefs, type_, channel):
    """True when this type may use the channel (email: any mode but "off")."""
    if (type_, channel) in LOCKED:
        return True
    value = prefs["types"].get(type_, _default(type_))[channel]
    return value != "off" if channel == "email" else bool(value)


def in_quiet_hours(prefs, local_time):
    """Whether a local `datetime.time` falls in the quiet hours (which may wrap past midnight)."""
    quiet = prefs.get("quiet_hours")
    if not quiet:
        return False
    start, end = (dt.time.fromisoformat(quiet[k]) for k in ("start", "end"))
    return start <= local_time < end if start < end else local_time >= start or local_time < end
