"""Experiment documents (I-14.10), collection `experiments`, keyed by the experiment key.

    {_id, description, hypothesis,
     flag: "onboarding_layout",        # a variant flag: its variants are the arms, its rollout/targeting the audience
     control: "a",                     # the baseline arm (one of the flag's variant keys)
     metric: "onboarding_completed",   # primary metric: an events.json event; conversion = the exposed user has it
     baseline, mde, alpha, power,      # pre-registration: expected control rate, smallest absolute uplift worth it
     min_sample_per_arm,               # computed at start from the above (fixed afterwards)
     status: "draft" | "running" | "stopped", started_at, stopped_at, created_at, updated_at, updated_by}

The pre-registered fields can't change once the experiment has started. No personal data.
"""
import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from flags.models import KEY_RE, LABEL_RE
from util.time_util import utcnow

PREREGISTERED = ("flag", "control", "metric", "baseline", "mde", "alpha", "power")


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str = Field(alias="_id")
    description: str = Field(default="", max_length=500)
    hypothesis: str = Field(default="", max_length=1000)
    flag: str
    control: str
    metric: str = Field(max_length=100)
    baseline: float = Field(gt=0, lt=1)
    mde: float = Field(gt=-1, lt=1)
    alpha: float = Field(default=0.05, gt=0, le=0.2)
    power: float = Field(default=0.8, ge=0.5, lt=1)
    min_sample_per_arm: Optional[int] = None
    status: Literal["draft", "running", "stopped"] = "draft"
    created_at: datetime.datetime = Field(default_factory=utcnow)
    started_at: Optional[datetime.datetime] = None
    stopped_at: Optional[datetime.datetime] = None
    updated_at: datetime.datetime = Field(default_factory=utcnow)
    updated_by: Optional[str] = None

    @field_validator("id", "flag")
    @classmethod
    def _key(cls, value):
        if not KEY_RE.match(value):
            raise ValueError("2–60 lowercase letters, digits or '_', starting with a letter")
        return value

    @field_validator("control")
    @classmethod
    def _label(cls, value):
        if not LABEL_RE.match(value):
            raise ValueError("a variant key")
        return value

    @model_validator(mode="after")
    def _rates(self):
        if self.mde == 0 or not 0 < self.baseline + self.mde < 1:
            raise ValueError("mde must be non-zero and baseline + mde a rate between 0 and 1")
        return self

    def to_bson(self):
        return self.model_dump(by_alias=True)
