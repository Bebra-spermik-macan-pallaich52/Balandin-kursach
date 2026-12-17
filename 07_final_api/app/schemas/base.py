from datetime import datetime
from typing import Annotated, ClassVar, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

Identifier = Annotated[int, Field(gt=0, le=9223372036854775807, strict=True)]
DepartmentCode = Annotated[str, StringConstraints(min_length=1, max_length=20)]
DepartmentName = Annotated[str, StringConstraints(min_length=1, max_length=200)]
PersonName = Annotated[str, StringConstraints(min_length=1, max_length=100)]
MiddleName = Annotated[str, StringConstraints(max_length=100)]
Position = Annotated[str, StringConstraints(min_length=1, max_length=150)]
Phone = Annotated[str, StringConstraints(min_length=1, max_length=30)]
Email = Annotated[
    str,
    StringConstraints(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"),
]
TaskTitle = Annotated[str, StringConstraints(min_length=1, max_length=250)]
Priority = Annotated[int, Field(ge=1, le=4, strict=True)]
StatusCode = Literal["new", "in_progress", "done", "cancelled"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def reject_zero_byte(cls, value):
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Строка содержит недопустимый нулевой символ")
        return value


class PartialInput(InputModel):
    nullable_fields: ClassVar[set[str]] = set()

    @field_validator("*", mode="before")
    @classmethod
    def reject_null(cls, value, info: ValidationInfo):
        if value is None and info.field_name not in cls.nullable_fields:
            raise ValueError("Поле не может быть null")
        return value


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
