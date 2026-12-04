"""Documents of the social collections (I-06.01, plans/06 §6.3). Build a document with `Model(...).to_bson()`;
pair keys and user lists are derived here, never trusted from input."""
import datetime as dt
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from social import COOLDOWN_DAYS, INVITE_TTL_DAYS, pair_key, pair_users
from util.time_util import utcnow

UserId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]{0,99}$")]
INVITE_STATUSES = ("pending", "accepted", "declined", "expired", "withdrawn", "blocked")
COOLDOWN_CAUSES = ("declined", "expired", "removed", "unblocked", "dismissed")
REPORT_CONTEXTS = ("card", "invite", "message", "contact")
REPORT_REASONS = ("spam", "harassment", "hate", "sexual", "scam", "impersonation", "underage", "other")
REPORT_STATUSES = ("open", "reviewing", "actioned", "dismissed")
INVITE_MESSAGE_MAX = 200
MESSAGE_MAX = 2000


class _Doc(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    def to_bson(self):
        return self.model_dump(by_alias=True, exclude_none=True)


class Shared(_Doc):
    values: list[Key] = Field(default_factory=list, max_length=10)
    goal_categories: list[Key] = Field(default_factory=list, max_length=10)
    intents: list[Key] = Field(default_factory=list, max_length=6)


class MatchCandidate(_Doc):
    user_id: UserId
    candidate_id: UserId
    score: float = Field(ge=0, le=1)
    shared: Shared = Field(default_factory=Shared)
    alias: Optional[Annotated[str, StringConstraints(max_length=60)]] = None
    computed_at: dt.datetime = Field(default_factory=utcnow)
    algo_version: Annotated[str, StringConstraints(min_length=1, max_length=20)]

    @model_validator(mode="after")
    def _two_people(self):
        if self.user_id == self.candidate_id:
            raise ValueError("a user can't be their own candidate")
        return self


class Invite(_Doc):
    id: str = Field(alias="_id")
    from_user: UserId
    to_user: UserId
    pair_key: Optional[str] = None
    status: Literal[INVITE_STATUSES] = "pending"
    message: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=INVITE_MESSAGE_MAX)]] = None
    preset_id: Optional[Key] = None
    alias_from: Optional[str] = None      # how the invitee sees the sender
    alias_to: Optional[str] = None        # how the sender saw the invitee
    created_at: dt.datetime = Field(default_factory=utcnow)
    responded_at: Optional[dt.datetime] = None
    expires_at: Optional[dt.datetime] = None
    withdrawn_at: Optional[dt.datetime] = None   # the sender withdrew a declined/blocked invite (looked pending)

    @model_validator(mode="after")
    def _derive(self):
        self.pair_key = pair_key(self.from_user, self.to_user)
        if self.expires_at is None:
            self.expires_at = self.created_at + dt.timedelta(days=INVITE_TTL_DAYS)
        if not self.message and not self.preset_id:
            raise ValueError("an invite needs a preset or a message")
        return self


class Contact(_Doc):
    id: str = Field(alias="_id")
    users: list[UserId] = Field(min_length=2, max_length=2)
    pair_key: Optional[str] = None
    active: bool = True
    invite_id: Optional[str] = None
    created_at: dt.datetime = Field(default_factory=utcnow)
    removed_at: Optional[dt.datetime] = None
    removed_by: Optional[UserId] = None

    @model_validator(mode="after")
    def _derive(self):
        self.pair_key = pair_key(*self.users)
        self.users = pair_users(*self.users)
        if self.removed_at is not None:
            self.active = False
        return self


class Block(_Doc):
    id: str = Field(alias="_id")
    blocker: UserId
    blocked: UserId
    created_at: dt.datetime = Field(default_factory=utcnow)
    reason: Optional[Annotated[str, StringConstraints(max_length=200)]] = None

    @model_validator(mode="after")
    def _two_people(self):
        if self.blocker == self.blocked:
            raise ValueError("a user can't block themselves")
        return self


class Cooldown(_Doc):
    users: list[UserId] = Field(min_length=2, max_length=2)
    pair_key: Optional[str] = None
    until: Optional[dt.datetime] = None
    cause: Literal[COOLDOWN_CAUSES]
    created_at: dt.datetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _derive(self):
        self.pair_key = pair_key(*self.users)
        self.users = pair_users(*self.users)
        if self.until is None:
            self.until = self.created_at + dt.timedelta(days=COOLDOWN_DAYS)
        return self


class Conversation(_Doc):
    id: str = Field(alias="_id")
    contact_id: str
    participants: list[UserId] = Field(min_length=2, max_length=2)
    closed: bool = False
    created_at: dt.datetime = Field(default_factory=utcnow)
    last_message_at: Optional[dt.datetime] = None
    last_message_preview_enc: Optional[str] = None   # I-13.19: util.field_crypto, aad preview:<id>
    purged_at: Optional[dt.datetime] = None      # I-06.24: messages deleted 90 days after the contact ended

    @model_validator(mode="after")
    def _derive(self):
        pair_key(*self.participants)
        self.participants = pair_users(*self.participants)
        return self


class Message(_Doc):
    id: str = Field(alias="_id")
    conversation_id: str
    sender: UserId
    body_enc: Annotated[str, StringConstraints(pattern=r"^enc1\.")]   # I-13.19: util.field_crypto, aad message:<id>
    created_at: dt.datetime = Field(default_factory=utcnow)
    edited_at: Optional[dt.datetime] = None
    deleted_at: Optional[dt.datetime] = None
    read_by: dict[UserId, dt.datetime] = Field(default_factory=dict)


class AbuseReport(_Doc):
    id: str = Field(alias="_id")
    reporter: UserId
    target_user: Optional[UserId] = None    # None once the reported account is erased
    context: Literal[REPORT_CONTEXTS]
    ref_id: Optional[Annotated[str, StringConstraints(max_length=100)]] = None
    reason: Literal[REPORT_REASONS]
    note: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]] = None
    status: Literal[REPORT_STATUSES] = "open"
    created_at: dt.datetime = Field(default_factory=utcnow)
    handled_by: Optional[UserId] = None
    handled_at: Optional[dt.datetime] = None

    @model_validator(mode="after")
    def _not_self(self):
        if self.target_user and self.target_user == self.reporter:
            raise ValueError("a user can't report themselves")
        return self
