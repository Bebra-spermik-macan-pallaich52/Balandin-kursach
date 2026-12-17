from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.access import limit_scope
from app.api.controllers.auth import Admin, Database, Manager
from app.models import Department, Employee, Task
from app.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
)
from app.services.records import get_record, save
from app.validation import Limit, Offset, RecordId

router = APIRouter()


@router.get("/departments", response_model=list[DepartmentRead], tags=["Подразделения"])
def list_departments(
    session: Database, actor: Manager, offset: Offset = 0, limit: Limit = 100
):
    statement = limit_scope(select(Department), Department, actor)
    return session.scalars(
        statement.order_by(Department.id).offset(offset).limit(limit)
    ).all()


@router.post(
    "/departments",
    response_model=DepartmentRead,
    status_code=201,
    tags=["Подразделения"],
)
def create_department(data: DepartmentCreate, session: Database, actor: Admin):
    department = Department(**data.model_dump())
    session.add(department)
    return save(session, department)


@router.get(
    "/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"]
)
def read_department(record_id: RecordId, session: Database, actor: Manager):
    return get_record(session, Department, record_id, actor)


@router.put(
    "/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"]
)
def replace_department(
    record_id: RecordId, data: DepartmentCreate, session: Database, actor: Admin
):
    department = get_record(session, Department, record_id, actor)
    for field, value in data.model_dump().items():
        setattr(department, field, value)
    return save(session, department)


@router.patch(
    "/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"]
)
def update_department(
    record_id: RecordId, data: DepartmentUpdate, session: Database, actor: Admin
):
    department = get_record(session, Department, record_id, actor)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)
    return save(session, department)


@router.delete("/departments/{record_id}", status_code=204, tags=["Подразделения"])
def delete_department(record_id: RecordId, session: Database, actor: Admin):
    department = get_record(session, Department, record_id, actor, lock=True)
    has_employees = (
        select(Employee.id).where(Employee.department_id == record_id).exists()
    )
    has_tasks = select(Task.id).where(Task.department_id == record_id).exists()
    if session.scalar(select(has_employees | has_tasks)):
        raise HTTPException(
            status_code=409, detail="Запись используется в других данных"
        )
    session.delete(department)
    save(session, deleting=True)
    return Response(status_code=204)
