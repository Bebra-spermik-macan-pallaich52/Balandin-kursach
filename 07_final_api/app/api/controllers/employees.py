from difflib import SequenceMatcher
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select

from app.access import limit_scope
from app.api.controllers.auth import Admin, Database, Manager
from app.models import Department, Employee, EmployeePersonalData
from app.schemas import (
    EmployeeCreate,
    EmployeeRead,
    EmployeeUpdate,
    PersonalDataInput,
    PersonalDataRead,
)
from app.services.records import get_record, require_reference, save
from app.validation import FilterId, Limit, Offset, RecordId

router = APIRouter()


@router.get("/employees", response_model=list[EmployeeRead], tags=["Сотрудники"])
def list_employees(
    session: Database,
    actor: Manager,
    offset: Offset = 0,
    limit: Limit = 100,
    last_name: Annotated[
        str | None, Query(min_length=1, max_length=100, pattern=r"[^\s]")
    ] = None,
    department_id: FilterId | None = None,
):
    statement = limit_scope(select(Employee), Employee, actor)
    if department_id is not None:
        statement = statement.where(Employee.department_id == department_id)
    if last_name is None:
        return session.scalars(
            statement.order_by(Employee.id).offset(offset).limit(limit)
        ).all()
    query = normalize_surname(last_name)
    scores = []
    candidates = statement.with_only_columns(Employee.id, Employee.last_name)
    for identifier, surname in session.execute(
        candidates.execution_options(yield_per=500)
    ):
        name = normalize_surname(surname)
        score = 1.0 if query in name else SequenceMatcher(None, query, name).ratio()
        if score >= 0.75:
            scores.append((-score, identifier))
    identifiers = [
        identifier for _, identifier in sorted(scores)[offset : offset + limit]
    ]
    employees = {
        employee.id: employee
        for employee in session.scalars(statement.where(Employee.id.in_(identifiers)))
    }
    return [
        employees[identifier] for identifier in identifiers if identifier in employees
    ]


def normalize_surname(value: str) -> str:
    return value.strip().casefold().replace("ё", "е")


@router.post(
    "/employees", response_model=EmployeeRead, status_code=201, tags=["Сотрудники"]
)
def create_employee(data: EmployeeCreate, session: Database, actor: Admin):
    require_reference(session, Department, data.department_id, "department_id")
    employee = Employee(**data.model_dump())
    session.add(employee)
    return save(session, employee)


@router.get("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def read_employee(record_id: RecordId, session: Database, actor: Manager):
    return get_record(session, Employee, record_id, actor)


def change_employee(record_id, data, session, actor, partial):
    employee = get_record(session, Employee, record_id, actor)
    fields = data.model_dump(exclude_unset=partial)
    require_reference(session, Department, fields.get("department_id"), "department_id")
    for field, value in fields.items():
        setattr(employee, field, value)
    return save(session, employee)


@router.put("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def replace_employee(
    record_id: RecordId, data: EmployeeCreate, session: Database, actor: Admin
):
    return change_employee(record_id, data, session, actor, partial=False)


@router.patch(
    "/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"]
)
def update_employee(
    record_id: RecordId, data: EmployeeUpdate, session: Database, actor: Admin
):
    return change_employee(record_id, data, session, actor, partial=True)


@router.delete("/employees/{record_id}", status_code=204, tags=["Сотрудники"])
def delete_employee(record_id: RecordId, session: Database, actor: Admin):
    session.delete(get_record(session, Employee, record_id, actor))
    save(session, deleting=True)
    return Response(status_code=204)


@router.get(
    "/employees/{record_id}/personal-data",
    response_model=PersonalDataRead,
    tags=["Кадровые данные"],
)
def read_personal_data(record_id: RecordId, session: Database, actor: Admin):
    data = session.get(EmployeePersonalData, record_id)
    if data is None:
        raise HTTPException(404, "Кадровая карточка не найдена")
    return data


@router.put(
    "/employees/{record_id}/personal-data",
    response_model=PersonalDataRead,
    tags=["Кадровые данные"],
)
def save_personal_data(
    record_id: RecordId, payload: PersonalDataInput, session: Database, actor: Admin
):
    employee = get_record(session, Employee, record_id, actor, lock=True)
    data = employee.personal_data
    if data is None:
        data = EmployeePersonalData(employee=employee)
        session.add(data)
    for field, value in payload.model_dump().items():
        setattr(data, field, value)
    return save(session, data)
