from datetime import datetime
from typing import Annotated, ClassVar, Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import (
    AfterValidator,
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


def validate_name(value: str) -> str:
    parts = value.replace("-", " ").replace("'", " ").replace("’", " ").split(" ")
    if value.casefold() == "string" or not all(part.isalpha() for part in parts):
        raise ValueError(
            "Укажите имя, фамилию или отчество буквами. Допустимы пробел, дефис и апостроф"
        )
    return value


def validate_position(value: str) -> str:
    if (
        value.casefold() == "string"
        or not any(c.isalpha() for c in value)
        or not value.isprintable()
    ):
        raise ValueError("Укажите название должности, например «Инженер»")
    return value


def validate_phone(value: str) -> str:
    digits = value.removeprefix("+")
    if not (10 <= len(digits) <= 15 and digits.isascii() and digits.isdecimal()):
        raise ValueError(
            "Телефон должен содержать от 10 до 15 цифр. В начале допустим знак +"
        )
    return value


def validate_address(value: str) -> str:
    try:
        # Учебные адреса в зоне .test допустимы. DNS при сохранении не запрашиваем.
        return validate_email(
            value, check_deliverability=False, test_environment=True, strict=True
        ).normalized
    except EmailNotValidError:
        raise ValueError("Укажите корректный адрес электронной почты") from None


PersonName = Annotated[
    str, StringConstraints(min_length=1, max_length=100), AfterValidator(validate_name)
]
MiddleName = PersonName
Position = Annotated[
    str,
    StringConstraints(min_length=1, max_length=150),
    AfterValidator(validate_position),
]
Phone = Annotated[
    str,
    AfterValidator(validate_phone),
    Field(
        description="От 10 до 15 цифр без разделителей, в начале допустим +",
        json_schema_extra={"pattern": r"^\+?[0-9]{10,15}$"},
    ),
]
Email = Annotated[
    str,
    StringConstraints(max_length=254),
    AfterValidator(validate_address),
    Field(json_schema_extra={"format": "email"}),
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
