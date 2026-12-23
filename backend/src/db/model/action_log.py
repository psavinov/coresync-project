"""Check-ins: one log per action occurrence (I-02.01, plans/02)."""
import datetime as dt
from typing import Literal, Optional

from pydantic import Field, StringConstraints
from typing_extensions import Annotated

from db.model.base import BaseMongoModel, new_id
from util.time_util import utcnow

# The user's local calendar day of the occurrence, "YYYY-MM-DD" (the same day the reminder showed).
OccurrenceDate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]
CheckInStatus = Literal["done", "skipped"]
# I-16.15: what got in the way of a skip (a chip after Skip; ai/themes.py THEMES)
SkipReason = Literal["time", "energy", "forgot", "plans_changed", "motivation", "other"]


class ActionLog(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    user_id: str
    action_id: str
    goal_id: Optional[str] = None            # as on the action (I-04.32)
    value_id: str
    occurrence_date: OccurrenceDate
    status: CheckInStatus
    amount: float = 1                                    # the action's progress_amount when first checked in (I-04.33)
    note: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=280)]] = None
    reason: Optional[SkipReason] = None                  # the user's chip (skips only)
    reason_inferred: Optional[SkipReason] = None         # derived from `note` when there's no chip (AI opt-in only)
    reason_score: Optional[float] = None
    created_at: dt.datetime = Field(default_factory=utcnow)
    updated_at: dt.datetime = Field(default_factory=utcnow)

    class Config:
        populate_by_name = True
