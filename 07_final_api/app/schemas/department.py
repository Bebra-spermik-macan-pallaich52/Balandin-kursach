from pydantic import (
    StrictBool,
)

from .base import (
    DepartmentCode,
    DepartmentName,
    InputModel,
    PartialInput,
    ReadModel,
)


class DepartmentCreate(InputModel):
    code: DepartmentCode
    name: DepartmentName
    is_active: StrictBool = True


class DepartmentUpdate(PartialInput):
    code: DepartmentCode | None = None
    name: DepartmentName | None = None
    is_active: StrictBool | None = None


class DepartmentRead(ReadModel):
    code: str
    name: str
    is_active: bool
