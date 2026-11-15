from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Department, Employee, Task, TaskStatusHistory, User
from app.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    EmployeeCreate,
    EmployeeRead,
    EmployeeUpdate,
    TaskCreate,
    TaskRead,
    TaskReplace,
    TaskUpdate,
)

router = APIRouter(prefix="/api/v1")
Database = Annotated[Session, Depends(get_session)]
RecordId = Annotated[int, Path(ge=1, le=9223372036854775807)]
Offset = Annotated[int, Query(ge=0, le=9223372036854775807)]
Limit = Annotated[int, Query(ge=1, le=100)]


def get_record(session, model, record_id, lock=False):
    statement = select(model).where(model.id == record_id)
    if lock:
        statement = statement.with_for_update()
    record = session.scalar(statement)
    if record is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    return record


def require_reference(session, model, record_id, field):
    if record_id is not None and session.get(model, record_id) is None:
        raise HTTPException(status_code=422, detail=f"{field}: связанная запись не найдена")


def save(session, record=None, deleting=False):
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        code = getattr(error.orig, "sqlstate", None)
        if code == "23505":
            raise HTTPException(status_code=409, detail="Запись с такими уникальными данными уже есть") from None
        if code == "23503":
            if deleting:
                raise HTTPException(status_code=409, detail="Запись используется в других данных") from None
            raise HTTPException(status_code=422, detail="Связанная запись не найдена") from None
        raise HTTPException(status_code=422, detail="Данные нарушают ограничения базы") from None
    if record is not None:
        session.refresh(record)
    return record


@router.get("/departments", response_model=list[DepartmentRead], tags=["Подразделения"])
def list_departments(session: Database, offset: Offset = 0, limit: Limit = 100):
    return session.scalars(select(Department).order_by(Department.id).offset(offset).limit(limit)).all()


@router.post("/departments", response_model=DepartmentRead, status_code=201, tags=["Подразделения"])
def create_department(data: DepartmentCreate, session: Database):
    department = Department(**data.model_dump())
    session.add(department)
    return save(session, department)


@router.get("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def read_department(record_id: RecordId, session: Database):
    return get_record(session, Department, record_id)


@router.put("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def replace_department(record_id: RecordId, data: DepartmentCreate, session: Database):
    department = get_record(session, Department, record_id)
    for field, value in data.model_dump().items():
        setattr(department, field, value)
    return save(session, department)


@router.patch("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def update_department(record_id: RecordId, data: DepartmentUpdate, session: Database):
    department = get_record(session, Department, record_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)
    return save(session, department)


@router.delete("/departments/{record_id}", status_code=204, tags=["Подразделения"])
def delete_department(record_id: RecordId, session: Database):
    session.delete(get_record(session, Department, record_id))
    save(session, deleting=True)
    return Response(status_code=204)


@router.get("/employees", response_model=list[EmployeeRead], tags=["Сотрудники"])
def list_employees(session: Database, offset: Offset = 0, limit: Limit = 100):
    return session.scalars(select(Employee).order_by(Employee.id).offset(offset).limit(limit)).all()


@router.post("/employees", response_model=EmployeeRead, status_code=201, tags=["Сотрудники"])
def create_employee(data: EmployeeCreate, session: Database):
    require_reference(session, Department, data.department_id, "department_id")
    employee = Employee(**data.model_dump())
    session.add(employee)
    return save(session, employee)


@router.get("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def read_employee(record_id: RecordId, session: Database):
    return get_record(session, Employee, record_id)


def change_employee(record_id, data, session, partial):
    employee = get_record(session, Employee, record_id)
    fields = data.model_dump(exclude_unset=partial)
    require_reference(session, Department, fields.get("department_id"), "department_id")
    for field, value in fields.items():
        setattr(employee, field, value)
    return save(session, employee)


@router.put("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def replace_employee(record_id: RecordId, data: EmployeeCreate, session: Database):
    return change_employee(record_id, data, session, partial=False)


@router.patch("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def update_employee(record_id: RecordId, data: EmployeeUpdate, session: Database):
    return change_employee(record_id, data, session, partial=True)


@router.delete("/employees/{record_id}", status_code=204, tags=["Сотрудники"])
def delete_employee(record_id: RecordId, session: Database):
    session.delete(get_record(session, Employee, record_id))
    save(session, deleting=True)
    return Response(status_code=204)


def validate_task(session, fields, task=None):
    for field, model in (
        ("department_id", Department),
        ("assignee_id", Employee),
        ("created_by_id", User),
        ("changed_by_id", User),
    ):
        require_reference(session, model, fields.get(field), field)
    created_at = task.created_at if task is not None else session.scalar(select(func.now()))
    due_at = fields.get("due_at", task.due_at if task is not None else None)
    if due_at is not None and due_at < created_at:
        raise HTTPException(status_code=422, detail="due_at: срок не может быть раньше создания задачи")
    status = fields.get("status_code", task.status_code if task is not None else "new")
    assignee = fields.get("assignee_id", task.assignee_id if task is not None else None)
    if status == "done" and assignee is None:
        raise HTTPException(status_code=422, detail="Для выполненной задачи нужен assignee_id")
    if task is not None and status != task.status_code and fields.get("changed_by_id") is None:
        raise HTTPException(status_code=422, detail="Для смены статуса нужен changed_by_id")
    return created_at


def record_status(session, task, previous_status, changed_by_id):
    if task.status_code == "done":
        task.completed_at = datetime.now(timezone.utc)
        task.completed_by_id = changed_by_id
    else:
        task.completed_at = None
        task.completed_by_id = None
    session.add(
        TaskStatusHistory(
            task=task,
            from_status_code=previous_status,
            to_status_code=task.status_code,
            changed_by_id=changed_by_id,
        )
    )


@router.get("/tasks", response_model=list[TaskRead], tags=["Задачи"])
def list_tasks(session: Database, offset: Offset = 0, limit: Limit = 100):
    return session.scalars(select(Task).order_by(Task.id).offset(offset).limit(limit)).all()


@router.post("/tasks", response_model=TaskRead, status_code=201, tags=["Задачи"])
def create_task(data: TaskCreate, session: Database):
    fields = data.model_dump()
    created_at = validate_task(session, fields)
    task = Task(**fields, created_at=created_at)
    session.add(task)
    record_status(session, task, None, data.created_by_id)
    return save(session, task)


@router.get("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def read_task(record_id: RecordId, session: Database):
    return get_record(session, Task, record_id)


def change_task(record_id, data, session, partial):
    task = get_record(session, Task, record_id, lock=True)
    fields = data.model_dump(exclude_unset=partial)
    validate_task(session, fields, task)
    changed_by_id = fields.pop("changed_by_id", None)
    previous_status = task.status_code
    for field, value in fields.items():
        setattr(task, field, value)
    if task.status_code != previous_status:
        record_status(session, task, previous_status, changed_by_id)
    return save(session, task)


@router.put("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def replace_task(record_id: RecordId, data: TaskReplace, session: Database):
    return change_task(record_id, data, session, partial=False)


@router.patch("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def update_task(record_id: RecordId, data: TaskUpdate, session: Database):
    return change_task(record_id, data, session, partial=True)


@router.delete("/tasks/{record_id}", status_code=204, tags=["Задачи"])
def delete_task(record_id: RecordId, session: Database):
    session.delete(get_record(session, Task, record_id, lock=True))
    save(session, deleting=True)
    return Response(status_code=204)
