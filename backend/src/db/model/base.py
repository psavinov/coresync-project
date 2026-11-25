import uuid
from typing import ClassVar

from pydantic import BaseModel, model_validator

from util.time_util import utcnow


def new_id():
    """Fresh UUID per instance (BE-03: never a module-level default)."""
    return str(uuid.uuid4())


class BaseMongoModel(BaseModel):
    JSON_EXCLUDE: ClassVar[set] = {"password", "token_version"}
    # Update models: fields that may be omitted but never explicitly set to null.
    NON_NULLABLE: ClassVar[frozenset] = frozenset()

    @model_validator(mode="after")
    def _reject_null_for_non_nullable(self):
        for field in self.NON_NULLABLE:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self

    def to_json(self):
        return self.model_dump_json(by_alias=True, exclude=self.JSON_EXCLUDE)

    def to_bson(self):
        data = self.model_dump(by_alias=True, exclude_none=True)
        if "_id" in data:
            data.pop("_id")
        return data

    def to_update_bson(self):
        """Only the fields the client actually sent (BE-04/BE-05), plus a fresh timestamp.

        An explicit `null` is kept so optional fields (e.g. a deadline) can be cleared.
        """
        data = self.model_dump(by_alias=True, exclude_unset=True)
        data.pop("_id", None)
        data["last_modified_date"] = utcnow()
        return data
