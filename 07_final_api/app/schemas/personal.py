from datetime import date
from typing import Annotated

from pydantic import (
    ConfigDict,
    StringConstraints,
)

from .base import InputModel


class PersonalDataInput(InputModel):
    passport_series: Annotated[str, StringConstraints(pattern=r"^[0-9]{4}$")]
    passport_number: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]
    passport_issued_by: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    passport_issued_on: date
    inn: Annotated[str, StringConstraints(pattern=r"^[0-9]{12}$")]
    snils: Annotated[str, StringConstraints(pattern=r"^[0-9]{11}$")]
    registration_address: Annotated[
        str, StringConstraints(min_length=1, max_length=500)
    ]


class PersonalDataRead(PersonalDataInput):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
