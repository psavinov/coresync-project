"""Flag documents (I-14.08), collection `flags`, keyed by the flag key.

    {_id: "new_canvas", description, type: "bool" | "variant",
     enabled: bool,                      # master switch: false = kill switch, everyone gets the default
     rollout: 0–100,                     # % of eligible users (sticky by user-id hash)
     variants: [{key, weight}],          # type "variant" only: split of the rolled-out users
     default_variant: "control",         # type "variant": what everyone else gets
     targeting: {locales: [...], roles: [...], cohorts: [...]},   # all given lists must match; empty = everyone
     salt: "new_canvas",                 # change it to reshuffle buckets
     version, updated_at, updated_by}

`users.cohorts` (list of strings, e.g. "beta") is set through the admin API; roles are RBAC role ids (the
default role included). Flags hold no personal data: no user ids, so account deletion has nothing to clean.
"""
import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from util.time_util import utcnow

KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,59}$")
LABEL_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,39}$")


class Variant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    weight: int = Field(ge=0, le=10_000)

    @field_validator("key")
    @classmethod
    def _key(cls, value):
        if not LABEL_RE.match(value):
            raise ValueError("variant key: lowercase letters, digits, '_', '-' or '.', at most 40 characters")
        return value


class Targeting(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locales: list[str] = Field(default_factory=list, max_length=50)
    roles: list[str] = Field(default_factory=list, max_length=50)
    cohorts: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("locales", "roles", "cohorts")
    @classmethod
    def _labels(cls, values):
        for value in values:
            if not isinstance(value, str) or not LABEL_RE.match(value):
                raise ValueError(f"invalid entry {value!r}")
        return sorted(set(values))


class Flag(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str = Field(alias="_id")
    description: str = Field(default="", max_length=500)
    type: Literal["bool", "variant"] = "bool"
    enabled: bool = False
    rollout: int = Field(default=0, ge=0, le=100)
    variants: list[Variant] = Field(default_factory=list, max_length=20)
    default_variant: Optional[str] = None
    targeting: Targeting = Field(default_factory=Targeting)
    salt: Optional[str] = Field(default=None, max_length=60)
    version: int = Field(default=1, ge=1)
    updated_at: datetime.datetime = Field(default_factory=utcnow)
    updated_by: Optional[str] = None

    @field_validator("id")
    @classmethod
    def _key(cls, value):
        if not KEY_RE.match(value):
            raise ValueError("flag key: 2–60 lowercase letters, digits or '_', starting with a letter")
        return value

    @model_validator(mode="after")
    def _shape(self):
        if self.type == "bool":
            if self.variants or self.default_variant:
                raise ValueError("a bool flag has no variants")
        else:
            keys = [v.key for v in self.variants]
            if len(keys) < 2 or len(set(keys)) != len(keys):
                raise ValueError("a variant flag needs at least two distinct variants")
            if sum(v.weight for v in self.variants) <= 0:
                raise ValueError("variant weights must add up to more than 0")
            if not self.default_variant:
                raise ValueError("a variant flag needs default_variant")
        if self.salt is None:
            self.salt = self.id
        return self

    def to_bson(self):
        return self.model_dump(by_alias=True)
