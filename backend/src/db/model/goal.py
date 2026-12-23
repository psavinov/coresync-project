from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, StringConstraints, model_validator
from typing_extensions import Annotated

from db.model.base import BaseMongoModel, new_id
from db.model.types import Amount, LongText, Title, Weight, TemplateKey
from util.time_util import utcnow


class Measure(BaseModel):
    """The target levels as numbers of one unit ("20 runs"), see util/goal_measure.py (I-04.33)."""
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30, pattern=r"^[^\x00-\x1f\x7f]*$")]
    min: Optional[Amount] = None
    mid: Optional[Amount] = None
    max: Optional[Amount] = None

    @model_validator(mode="after")
    def _levels(self):
        numbers = [n for n in (self.min, self.mid, self.max) if n is not None]
        if not numbers:
            raise ValueError("measure needs a number for at least one level")
        if any(b <= a for a, b in zip(numbers, numbers[1:])):
            raise ValueError("measure numbers must grow from min to max")
        return self


class Goal(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    user_id: str = Field(...)
    value_id: str = Field(...)
    title: Title = Field(...)
    weight: Weight = Field(...)
    min: Optional[LongText] = None
    mid: Optional[LongText] = None
    max: Optional[LongText] = None
    measure: Optional[Measure] = None    # I-04.33: levels in numbers; check-ins add up to them
    achieved: Optional[bool] = False
    # I-04.09: highest target level reached on the ladder (Minimum → Target → Stretch); null = none yet
    reached: Optional[Literal["min", "mid", "max"]] = None
    reached_at: Optional[datetime] = None
    deadline: Optional[datetime] = None  # user's local date (see util/time_util.py)
    parent_goal_id: Optional[str] = None
    position: Optional[int] = Field(default=None, ge=0)   # B-115: order among its siblings (0 first); set by the API
    create_date: datetime = Field(default_factory=utcnow)
    last_modified_date: datetime = Field(default_factory=utcnow)
    version: int = Field(default=0, ge=0)   # I-15.06: bumped by every PATCH; the ETag is "<version>"
    archived_at: Optional[datetime] = None  # I-04.05: set while archived; purged 30 days later
    template_id: Optional[TemplateKey] = None  # I-03.05: the suggestion template it came from (null = own wording)

    class Config:
        populate_by_name = True
        json_schema_extra = {"example": {"title": "Earn money", "value_id": "066de609", "weight": 1}}


class GoalUpdate(BaseMongoModel):
    NON_NULLABLE = frozenset({"title", "weight", "achieved"})

    title: Optional[Title] = None
    weight: Optional[Weight] = None
    min: Optional[LongText] = None
    mid: Optional[LongText] = None
    max: Optional[LongText] = None
    measure: Optional[Measure] = None    # explicit null: back to words only
    achieved: Optional[bool] = None
    reached: Optional[Literal["min", "mid", "max"]] = None  # explicit null clears it (I-04.09)
    deadline: Optional[datetime] = None  # explicit null clears the deadline
