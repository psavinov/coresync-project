from datetime import datetime
from typing import Literal
from pydantic import Field
from db.model.base import BaseMongoModel, new_id
from util.time_util import utcnow

class Notification(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    user_id: str = Field(...)
    action_id: str = Field(...)
    mode: int = Field(...)
    expire_at: datetime = Field(...)
    create_date: datetime = Field(default_factory=utcnow)
    last_modified_date: datetime = Field(default_factory=utcnow)

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "_id": "066de609-b04a-4b30-b46c-32537c7f1f6e",
                "user_id": "066de609-b04a-4b30-b46c-32537c7f1f61",
                "action_id": "066de609-b04a-4b30-b46c-32537c7f1f62",
                "mode": 1,
                "create_date": "2024-01-01T00:00:00",
                "last_modified_date": "2024-01-01T00:00:00",

            }
        }

class NotificationUpdate(BaseMongoModel):
    """Client payload: only the mode. user_id/action_id come from the URL (BE-09)."""
    mode: Literal[1, 2]  # 1 = skip today, 2 = stop until the action ends

    class Config:
        json_schema_extra = {
            "example": {
                "mode": 2
            }
        }