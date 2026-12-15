"""Inbox notification (I-08.02, plans/08 §8.3.1).

    {_id: ULID, user_id, type, data: {ids…}, i18n: {code, params}, priority, created_at, read_at?,
     delivered: {sse_at?, push_at?, email_at?}, dedupe_key?, cleared_at?, cleared_batch?}

B-110: `cleared_at` hides a notification from the inbox (the user dismissed it or cleared the read ones). The document
stays until the 90-day TTL, so its dedupe key still blocks a repeat; `cleared_batch` lets one clear be undone.

`data` holds ids and small params only; the frontend renders text from `i18n.code` (plan 1).
"""
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing_extensions import Annotated

from util.time_util import utcnow
from util.ulid import new_ulid

TYPES = ("reminder.due", "invite.received", "invite.accepted", "message.received", "report.ready", "insight.new",
         "system.notice", "security.alert")
PRIORITIES = ("low", "normal", "high")
Code = Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]{1,63}$")]
DedupeKey = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class I18n(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    params: dict[str, Any] = Field(default_factory=dict)


class InboxNotification(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str = Field(default_factory=new_ulid, alias="_id")
    user_id: str = Field(min_length=1)
    type: Literal[TYPES]
    data: dict[str, Any] = Field(default_factory=dict)
    i18n: I18n
    priority: Literal[PRIORITIES] = "normal"
    created_at: datetime = Field(default_factory=utcnow)
    read_at: Optional[datetime] = None
    delivered: dict[str, datetime] = Field(default_factory=dict)
    dedupe_key: Optional[DedupeKey] = None

    def to_bson(self):
        doc = self.model_dump(by_alias=True)
        if doc["dedupe_key"] is None:
            doc.pop("dedupe_key")        # the unique index is partial on existing keys
        return doc
