from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, MISSING, model_validator

from app.models.source import SourceType


class SourceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    type: SourceType
    name: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=1, max_length=1000)
    enabled: bool = True


class SourceUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    type: SourceType
    name: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=1, max_length=1000)
    enabled: bool


PATCH_SCHEMA_EXTRA: dict[str, Any] = {"minProperties": 1}


class SourcePatch(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra=PATCH_SCHEMA_EXTRA,
    )

    type: SourceType | MISSING = MISSING
    name: str | MISSING = Field(default=MISSING, min_length=1, max_length=100)
    url: str | MISSING = Field(default=MISSING, min_length=1, max_length=1000)
    enabled: bool | MISSING = MISSING

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "SourcePatch":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: SourceType
    name: str
    url: str
    enabled: bool
    created_at: datetime