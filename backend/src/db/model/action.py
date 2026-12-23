from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

from db.model.base import BaseMongoModel, new_id
from db.model.types import ActionType, Amount, DurationMinutes, LocalDay, LongText, RepeatRule, TemplateKey, Weekdays
from util.time_util import utcnow


def _check_schedule(model):
    if model.repeat and not model.repeat_rule:
        raise ValueError("repeat_rule is required for repeating actions")
    if model.repeat and model.start_date and model.end_date and model.end_date.date() < model.start_date.date():
        raise ValueError("end_date must not be before start_date")
    return model


class Pause(BaseModel):
    """Local days on which the action isn't due: `from` (inclusive) up to `until`, the first active day again
    (missing: until resumed). Written by the server only."""
    from_: LocalDay = Field(..., alias="from")
    until: Optional[LocalDay] = None
    source: Literal["action", "account", "renew"] = "action"   # who paused, see util/pauses.py

    class Config:
        populate_by_name = True


class Action(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    user_id: str = Field(...)
    goal_id: Optional[str] = None            # none: an everyday action right under its value (I-04.32)
    value_id: str = Field(...)
    summary: LongText = Field(..., min_length=1)
    repeat: bool = Field(default=False)
    notify: bool = Field(default=False)
    type: ActionType = Field(...)
    # User's local wall-clock times (see util/time_util.py). end_date: the last day of a repeating action, or nothing
    # for an open-ended one (I-04.28); older clients also put the end time in it (util.date_util.action_minutes).
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    duration_minutes: Optional[DurationMinutes] = None
    repeat_rule: Optional[RepeatRule] = None
    weekdays: Optional[Weekdays] = None      # weekly / bi-weekly on these days; none: on start_date's weekday (I-04.31)
    progress_amount: Amount = 1              # what one done check-in adds to its goal's measure (I-04.33)
    pauses: list[Pause] = Field(default_factory=list)   # I-04.28: days that are not due, see Pause
    create_date: datetime = Field(default_factory=utcnow)
    last_modified_date: datetime = Field(default_factory=utcnow)
    version: int = Field(default=0, ge=0)   # I-15.06: bumped by every PATCH; the ETag is "<version>"
    archived_at: Optional[datetime] = None  # I-04.05: set while archived; purged 30 days later
    template_id: Optional[TemplateKey] = None  # I-03.05: the suggestion template it came from (null = own wording)

    @model_validator(mode="after")
    def _schedule(self):
        return _check_schedule(self)

    class Config:
        populate_by_name = True
        json_schema_extra = {"example": {"summary": "Earn money", "goal_id": "066de609", "type": "min"}}


class ActionUpdate(BaseMongoModel):
    NON_NULLABLE = frozenset({"summary", "repeat", "notify", "type", "progress_amount"})

    summary: Optional[LongText] = Field(default=None, min_length=1)
    repeat: Optional[bool] = None
    notify: Optional[bool] = None
    type: Optional[ActionType] = None   # I-04.13: move the action to another target level (min | mid | max)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    duration_minutes: Optional[DurationMinutes] = None
    repeat_rule: Optional[RepeatRule] = None
    weekdays: Optional[Weekdays] = None
    progress_amount: Optional[Amount] = None

    @model_validator(mode="after")
    def _date_order(self):
        # The full schedule is re-validated on the merged document in the controller.
        if self.start_date and self.end_date and self.repeat and self.end_date.date() < self.start_date.date():
            raise ValueError("end_date must not be before start_date")
        return self
