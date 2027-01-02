from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, MISSING, model_validator


class KeywordCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    word: str = Field(min_length=1, max_length=100)


KEYWORD_PATCH_SCHEMA_EXTRA: dict[str, Any] = {"minProperties": 1}


class KeywordPatch(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra=KEYWORD_PATCH_SCHEMA_EXTRA,
    )

    word: str | MISSING = Field(default=MISSING, min_length=1, max_length=100)

    @model_validator(mode="after")
    def require_word(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self


class KeywordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    word: str