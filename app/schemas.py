from datetime import date, datetime
from typing import Annotated, ClassVar, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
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


class DepartmentCreate(InputModel):
    code: DepartmentCode
    name: DepartmentName
    is_active: StrictBool = True


class DepartmentUpdate(PartialInput):
    code: DepartmentCode | None = None
    name: DepartmentName | None = None
    is_active: StrictBool | None = None


class EmployeeCreate(InputModel):
    department_id: Identifier
    last_name: PersonName
    first_name: PersonName
    middle_name: MiddleName | None = None
    position: Position
    email: Email
    phone: Phone
    is_active: StrictBool = True


class EmployeeUpdate(PartialInput):
    nullable_fields = {"middle_name"}

    department_id: Identifier | None = None
    last_name: PersonName | None = None
    first_name: PersonName | None = None
    middle_name: MiddleName | None = None
    position: Position | None = None
    email: Email | None = None
    phone: Phone | None = None
    is_active: StrictBool | None = None


class TaskFields(InputModel):
    department_id: Identifier
    title: TaskTitle
    description: str | None = None
    assignee_id: Identifier | None = None
    status_code: StatusCode = "new"
    priority: Priority = 2
    due_at: AwareDatetime | None = None
    is_archived: StrictBool = False


class TaskCreate(TaskFields):
    created_by_id: Identifier | None = None


class TaskReplace(TaskFields):
    changed_by_id: Identifier | None = None


class TaskUpdate(PartialInput):
    nullable_fields = {"description", "assignee_id", "due_at", "changed_by_id"}

    department_id: Identifier | None = None
    title: TaskTitle | None = None
    description: str | None = None
    assignee_id: Identifier | None = None
    status_code: StatusCode | None = None
    priority: Priority | None = None
    due_at: AwareDatetime | None = None
    is_archived: StrictBool | None = None
    changed_by_id: Identifier | None = None


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class DepartmentRead(ReadModel):
    code: str
    name: str
    is_active: bool


class EmployeeRead(ReadModel):
    department_id: int
    last_name: str
    first_name: str
    middle_name: str | None
    position: str
    email: str
    phone: str
    is_active: bool


class TaskRead(ReadModel):
    department_id: int
    title: str
    description: str | None
    assignee_id: int | None
    created_by_id: int
    status_code: str
    priority: int
    due_at: datetime | None
    completed_at: datetime | None
    completed_by_id: int | None
    is_archived: bool
    is_overdue: bool


class PersonalDataInput(InputModel):
    passport_series: Annotated[str, StringConstraints(pattern=r"^[0-9]{4}$")]
    passport_number: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]
    passport_issued_by: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    passport_issued_on: date
    inn: Annotated[str, StringConstraints(pattern=r"^[0-9]{12}$")]
    snils: Annotated[str, StringConstraints(pattern=r"^[0-9]{11}$")]
    registration_address: Annotated[str, StringConstraints(min_length=1, max_length=500)]


class PersonalDataRead(PersonalDataInput):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
