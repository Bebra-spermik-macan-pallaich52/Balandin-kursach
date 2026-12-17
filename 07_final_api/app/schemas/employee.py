from pydantic import (
    StrictBool,
)

from .base import (
    Email,
    Identifier,
    InputModel,
    MiddleName,
    PartialInput,
    PersonName,
    Phone,
    Position,
    ReadModel,
)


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


class EmployeeRead(ReadModel):
    department_id: int
    last_name: str
    first_name: str
    middle_name: str | None
    position: str
    email: str
    phone: str
    is_active: bool
