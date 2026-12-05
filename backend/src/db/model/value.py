from datetime import datetime
from typing import Optional

from pydantic import Field

from db.model.base import BaseMongoModel, new_id
from db.model.types import HexColor, Title, Weight, TemplateKey
from util.time_util import utcnow


class Value(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    user_id: str = Field(...)
    title: Title = Field(...)
    custom: bool = Field(default=False)
    weight: Weight = Field(...)
    color: HexColor = Field(...)
    create_date: datetime = Field(default_factory=utcnow)
    last_modified_date: datetime = Field(default_factory=utcnow)
    version: int = Field(default=0, ge=0)   # I-15.06: bumped by every PATCH; the ETag is "<version>"
    archived_at: Optional[datetime] = None  # I-04.05: set while archived; purged 30 days later
    template_key: Optional[TemplateKey] = None  # I-03.05: the suggestion template it came from (null = own wording)
    position: Optional[int] = Field(default=None, ge=0)   # I-04.10: the user's own order (0 first); set by the API

    class Config:
        populate_by_name = True
        json_schema_extra = {"example": {"title": "family", "custom": False, "weight": 1, "color": "#ff0000"}}


class ValueUpdate(BaseMongoModel):
    NON_NULLABLE = frozenset({"title", "custom", "weight", "color"})

    title: Optional[Title] = None
    custom: Optional[bool] = None
    weight: Optional[Weight] = None
    color: Optional[HexColor] = None
    template_key: Optional[TemplateKey] = None   # I-03.05: null unlinks (the value becomes the user's own wording)
