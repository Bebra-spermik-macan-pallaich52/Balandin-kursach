from pydantic import (
    ConfigDict,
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
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "department_id": 1,
                    "last_name": "Соколов",
                    "first_name": "Павел",
                    "middle_name": "Игоревич",
                    "position": "Инженер",
                    "email": "sokolov@example.test",
                    "phone": "+79123456789",
                    "is_active": True,
                }
            ]
        }
    )

    department_id: Identifier
    last_name: PersonName
    first_name: PersonName
    middle_name: MiddleName | None = None
    position: Position
    email: Email
    phone: Phone
    is_active: StrictBool = True


class EmployeeUpdate(PartialInput):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"position": "Старший инженер", "phone": "+79123456780"}]
        }
    )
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
