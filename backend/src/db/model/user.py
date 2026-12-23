from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from db.model.base import BaseMongoModel, new_id
from db.model.types import AgeRange, Email, Gender, Language, LocalDay, Name, ShortText, Theme, Timezone
from util.time_util import utcnow


class AccountPause(BaseModel):
    from_: LocalDay = Field(..., alias="from")
    until: Optional[LocalDay] = None

    class Config:
        populate_by_name = True


class User(BaseMongoModel):
    id: str = Field(default_factory=new_id, alias="_id")
    name: Name = Field(...)
    email: Email = Field(...)
    source: str = Field(...)
    password: Optional[str] = None
    email_verified: bool = Field(default=False)
    token_version: int = Field(default=0)
    gender: Gender = None
    age_range: AgeRange = None
    location: Optional[ShortText] = None
    timezone: Timezone = None
    language: Language = "en"
    theme: Theme = "system"            # absent on older documents → "system"; no migration
    date_of_birth: Optional[datetime] = None
    create_date: datetime = Field(default_factory=utcnow)
    last_modified_date: datetime = Field(default_factory=utcnow)
    agreed_with_terms: bool = Field(...)
    subscribed_to_news: bool = Field(...)
    analytics_consent: bool = Field(default=False)   # set only through consents (I-14.05)
    ai_opt_in: bool = Field(default=False)           # set only through consents (kind ai_suggestions, I-16.05)
    token: Optional[str] = None
    paused: Optional[AccountPause] = None            # set only by "Pause everything" (I-04.30, util/pauses.py)

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "_id": "066de609-b04a-4b30-b46c-32537c7f1f6e",
                "name": "Don Quixote",
                "email": "quixote@cervantes.miguel",
                "source": "google",
                "password": "12345678",
                "date_of_birth": "1985-12-17T00:00:00",
                "create_date": "2024-01-01T00:00:00",
                "last_modified_date": "2024-01-01T00:00:00",
                "agreed_with_terms": True,
                "subscribed_to_news": False
            }
        }

class UserUpdate(BaseMongoModel):
    NON_NULLABLE = frozenset({"name", "email", "subscribed_to_news", "language", "theme"})

    name: Optional[Name] = None
    subscribed_to_news: Optional[bool] = None
    date_of_birth: Optional[datetime] = None
    email: Optional[Email] = None
    gender: Gender = None
    age_range: AgeRange = None
    location: Optional[ShortText] = None
    timezone: Timezone = None
    language: Optional[Language] = None
    theme: Optional[Theme] = None

    class Config:
        json_schema_extra = {
            "example": {
                "subscribed_to_news": True
            }
        }