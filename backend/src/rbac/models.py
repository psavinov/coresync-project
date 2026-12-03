"""RBAC data models (I-07.02, plans/07 §7.4), validated against the feature registry (rbac/features.py).

* `FeatureGrant` — one role value: `{"enabled": bool}` for a bool feature, `{"limit": int | None}` for a limit.
* `Role` — `features` maps registry keys to grants; an unknown key or a value of the wrong type is a
  validation error, so a typo can't silently grant nothing.
* `Assignment` — a user holding a role, granted manually, by billing or by the system; optionally expiring.
* `RbacSettings` — the global default role (every user implicitly has it) and the cache version.

Plain Pydantic models with no database access; repositories (I-07.03+) store them with `to_bson()`.
"""
import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from rbac.features import FeatureError, validate_value
from util.time_util import utcnow

ROLE_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")
BUILT_IN_ROLES = ("free", "advanced", "premium", "moderator", "admin")
# Roles the billing webhook may never grant, whatever `assignable_by_billing` says (§7.6).
STAFF_ROLES = ("moderator", "admin")
SOURCES = ("manual", "billing", "system")


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    def to_bson(self):
        return self.model_dump(by_alias=True, exclude_none=True)


class FeatureGrant(_Model):
    enabled: Optional[bool] = None
    limit: Optional[int] = Field(default=None, ge=0)


def _check_role_id(value):
    if not isinstance(value, str) or not ROLE_ID_RE.match(value):
        raise ValueError("role id must be 2–40 characters: lowercase letters, digits, '-' or '_', starting with a letter")
    return value


class Role(_Model):
    id: str = Field(alias="_id")
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    features: dict[str, dict] = Field(default_factory=dict)
    built_in: bool = False
    assignable_by_billing: bool = False
    rank: int = Field(default=0, ge=0, le=1000)    # tier order for upgrade hints: higher = a bigger plan (I-07.13)
    version: int = Field(default=1, ge=1)
    updated_at: datetime.datetime = Field(default_factory=utcnow)
    updated_by: Optional[str] = None

    @field_validator("id")
    @classmethod
    def _role_id(cls, value):
        return _check_role_id(value)

    @field_validator("features", mode="before")
    @classmethod
    def _features_against_registry(cls, value):
        if not isinstance(value, dict):
            raise ValueError("features must be an object")
        out, errors = {}, []
        for key, grant in value.items():
            if isinstance(grant, FeatureGrant):
                grant = grant.model_dump(exclude_unset=True)
            try:
                out[key] = validate_value(key, grant)
            except FeatureError as exc:
                errors.append(str(exc))
        if errors:
            raise ValueError("; ".join(errors))
        return out

    @model_validator(mode="after")
    def _staff_roles_are_never_billable(self):
        if self.assignable_by_billing and self.id in STAFF_ROLES:
            raise ValueError(f"{self.id} can't be assignable by billing")
        return self

    def grant(self, key):
        """This role's FeatureGrant for `key`, or None when the role doesn't define it."""
        value = self.features.get(key)
        return FeatureGrant(**value) if value is not None else None


class Assignment(_Model):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(min_length=1, max_length=64)
    role: str
    source: Literal["manual", "billing", "system"] = "manual"
    granted_by: Optional[str] = None
    granted_at: datetime.datetime = Field(default_factory=utcnow)
    expires_at: Optional[datetime.datetime] = None
    revoked_at: Optional[datetime.datetime] = None
    revoked_by: Optional[str] = None
    note: str = Field(default="", max_length=500)

    @field_validator("role")
    @classmethod
    def _role_id(cls, value):
        return _check_role_id(value)

    @model_validator(mode="after")
    def _consistent(self):
        if self.expires_at is not None and self.expires_at <= self.granted_at:
            raise ValueError("expires_at must be after granted_at")
        if self.source == "billing" and self.role in STAFF_ROLES:
            raise ValueError(f"billing can't grant {self.role}")
        if self.revoked_by is not None and self.revoked_at is None:
            raise ValueError("revoked_by needs revoked_at")
        return self

    def is_active(self, now=None):
        now = now or utcnow()
        return self.revoked_at is None and (self.expires_at is None or self.expires_at > now)


class RbacSettings(_Model):
    id: Literal["global"] = Field(default="global", alias="_id")
    default_role: str = "free"
    version: int = Field(default=1, ge=1)

    @field_validator("default_role")
    @classmethod
    def _role_id(cls, value):
        return _check_role_id(value)
