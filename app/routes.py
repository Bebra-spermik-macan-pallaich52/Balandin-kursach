from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.access import check_department, limit_scope
from app.auth import Actor, Admin, Database, Manager
from app.models import Department, Employee, EmployeePersonalData, Task, TaskStatusHistory
from app.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    EmployeeCreate,
    EmployeeRead,
    PersonalDataInput,
    PersonalDataRead,
    StatusCode,
    EmployeeUpdate,
    TaskCreate,
    TaskRead,
    TaskReplace,
    TaskUpdate,
)

router = APIRouter(prefix="/api/v1")
RecordId = Annotated[int, Path(ge=1, le=9223372036854775807)]
FilterId = Annotated[int, Query(ge=1, le=9223372036854775807)]
Offset = Annotated[int, Query(ge=0, le=9223372036854775807)]
Limit = Annotated[int, Query(ge=1, le=100)]


def get_record(session, model, record_id, actor, lock=False):
    statement = limit_scope(select(model).where(model.id == record_id), model, actor)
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
def list_departments(session: Database, actor: Manager, offset: Offset = 0, limit: Limit = 100):
    statement = limit_scope(select(Department), Department, actor)
    return session.scalars(statement.order_by(Department.id).offset(offset).limit(limit)).all()


@router.post("/departments", response_model=DepartmentRead, status_code=201, tags=["Подразделения"])
def create_department(data: DepartmentCreate, session: Database, actor: Admin):
    department = Department(**data.model_dump())
    session.add(department)
    return save(session, department)


@router.get("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def read_department(record_id: RecordId, session: Database, actor: Manager):
    return get_record(session, Department, record_id, actor)


@router.put("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def replace_department(record_id: RecordId, data: DepartmentCreate, session: Database, actor: Admin):
    department = get_record(session, Department, record_id, actor)
    for field, value in data.model_dump().items():
        setattr(department, field, value)
    return save(session, department)


@router.patch("/departments/{record_id}", response_model=DepartmentRead, tags=["Подразделения"])
def update_department(record_id: RecordId, data: DepartmentUpdate, session: Database, actor: Admin):
    department = get_record(session, Department, record_id, actor)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)
    return save(session, department)


@router.delete("/departments/{record_id}", status_code=204, tags=["Подразделения"])
def delete_department(record_id: RecordId, session: Database, actor: Admin):
    session.delete(get_record(session, Department, record_id, actor))
    save(session, deleting=True)
    return Response(status_code=204)


@router.get("/employees", response_model=list[EmployeeRead], tags=["Сотрудники"])
def list_employees(
    session: Database, actor: Manager, offset: Offset = 0, limit: Limit = 100,
    last_name: Annotated[str | None, Query(min_length=1, max_length=100, pattern=r"[^\s]")] = None,
    department_id: FilterId | None = None,
):
    statement = limit_scope(select(Employee), Employee, actor)
    if department_id is not None:
        statement = statement.where(Employee.department_id == department_id)
    if last_name is None:
        return session.scalars(statement.order_by(Employee.id).offset(offset).limit(limit)).all()
    query = normalize_surname(last_name)
    scores = []
    candidates = statement.with_only_columns(Employee.id, Employee.last_name)
    for identifier, surname in session.execute(candidates.execution_options(yield_per=500)):
        name = normalize_surname(surname)
        score = 1.0 if query in name else SequenceMatcher(None, query, name).ratio()
        if score >= 0.75:
            scores.append((-score, identifier))
    identifiers = [identifier for _, identifier in sorted(scores)[offset:offset + limit]]
    employees = {employee.id: employee for employee in session.scalars(
        statement.where(Employee.id.in_(identifiers))
    )}
    return [employees[identifier] for identifier in identifiers if identifier in employees]


def normalize_surname(value: str) -> str:
    return value.strip().casefold().replace("ё", "е")


@router.post("/employees", response_model=EmployeeRead, status_code=201, tags=["Сотрудники"])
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
def replace_employee(record_id: RecordId, data: EmployeeCreate, session: Database, actor: Admin):
    return change_employee(record_id, data, session, actor, partial=False)


@router.patch("/employees/{record_id}", response_model=EmployeeRead, tags=["Сотрудники"])
def update_employee(record_id: RecordId, data: EmployeeUpdate, session: Database, actor: Admin):
    return change_employee(record_id, data, session, actor, partial=True)


@router.delete("/employees/{record_id}", status_code=204, tags=["Сотрудники"])
def delete_employee(record_id: RecordId, session: Database, actor: Admin):
    session.delete(get_record(session, Employee, record_id, actor))
    save(session, deleting=True)
    return Response(status_code=204)


@router.get("/employees/{record_id}/personal-data", response_model=PersonalDataRead, tags=["Кадровые данные"])
def read_personal_data(record_id: RecordId, session: Database, actor: Admin):
    data = session.get(EmployeePersonalData, record_id)
    if data is None:
        raise HTTPException(404, "Кадровая карточка не найдена")
    return data


@router.put("/employees/{record_id}/personal-data", response_model=PersonalDataRead, tags=["Кадровые данные"])
def save_personal_data(record_id: RecordId, payload: PersonalDataInput, session: Database, actor: Admin):
    employee = get_record(session, Employee, record_id, actor, lock=True)
    data = employee.personal_data
    if data is None:
        data = EmployeePersonalData(employee=employee)
        session.add(data)
    for field, value in payload.model_dump().items():
        setattr(data, field, value)
    return save(session, data)


def validate_task(session, fields, actor, task=None):
    department = fields.get("department_id", task.department_id if task is not None else None)
    if actor.role_code != "employee":
        check_department(actor, department)
    require_reference(session, Department, fields.get("department_id"), "department_id")
    assignee = fields.get("assignee_id", task.assignee_id if task is not None else None)
    if assignee is not None and (task is None or (department, assignee) != (task.department_id, task.assignee_id)):
        assigned_employee = session.get(Employee, assignee, with_for_update={"read": True})
        if (assigned_employee is None or assigned_employee.department_id != department
                or not assigned_employee.is_active):
            raise HTTPException(422, "Исполнитель должен быть действующим сотрудником подразделения задачи")
    created_at = task.created_at if task is not None else session.scalar(select(func.now()))
    due_at = fields.get("due_at", task.due_at if task is not None else None)
    if due_at is not None and due_at < created_at:
        raise HTTPException(status_code=422, detail="due_at: срок не может быть раньше создания задачи")
    status = fields.get("status_code", task.status_code if task is not None else "new")
    if status == "done" and assignee is None:
        raise HTTPException(status_code=422, detail="Для выполненной задачи нужен assignee_id")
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
def list_tasks(
    session: Database, actor: Actor, offset: Offset = 0, limit: Limit = 100,
    status_code: StatusCode | None = None, overdue: bool | None = None,
    department_id: FilterId | None = None, assignee_id: FilterId | None = None,
    archived: bool | None = None,
):
    statement = limit_scope(select(Task), Task, actor)
    for column, value in (
        (Task.status_code, status_code), (Task.is_overdue, overdue),
        (Task.department_id, department_id), (Task.assignee_id, assignee_id),
        (Task.is_archived, archived),
    ):
        if value is not None:
            statement = statement.where(column == value)
    return session.scalars(statement.order_by(Task.id).offset(offset).limit(limit)).all()


def check_actor_id(requested_id, actor):
    if requested_id is not None and requested_id != actor.id:
        raise HTTPException(422, "Идентификатор действия должен совпадать с учётной записью")


@router.post("/tasks", response_model=TaskRead, status_code=201, tags=["Задачи"])
def create_task(data: TaskCreate, session: Database, actor: Manager):
    fields = data.model_dump()
    check_actor_id(fields.pop("created_by_id"), actor)
    fields["created_by_id"] = actor.id
    created_at = validate_task(session, fields, actor)
    task = Task(**fields, created_at=created_at)
    session.add(task)
    record_status(session, task, None, actor.id)
    return save(session, task)


@router.get("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def read_task(record_id: RecordId, session: Database, actor: Actor):
    return get_record(session, Task, record_id, actor)


def change_task(record_id, data, session, actor, partial):
    task = get_record(session, Task, record_id, actor, lock=True)
    fields = data.model_dump(exclude_unset=partial)
    check_actor_id(fields.pop("changed_by_id", None), actor)
    if actor.role_code == "employee":
        if fields != {"status_code": "in_progress"} or task.status_code != "new" or task.is_archived:
            raise HTTPException(403, "Работник может только взять свою назначенную задачу в работу")
    validate_task(session, fields, actor, task)
    previous_status = task.status_code
    for field, value in fields.items():
        setattr(task, field, value)
    if task.status_code != previous_status:
        record_status(session, task, previous_status, actor.id)
    return save(session, task)


@router.put("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def replace_task(record_id: RecordId, data: TaskReplace, session: Database, actor: Manager):
    return change_task(record_id, data, session, actor, partial=False)


@router.patch("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def update_task(record_id: RecordId, data: TaskUpdate, session: Database, actor: Actor):
    return change_task(record_id, data, session, actor, partial=True)


@router.delete("/tasks/{record_id}", status_code=204, tags=["Задачи"])
def delete_task(record_id: RecordId, session: Database, actor: Manager):
    session.delete(get_record(session, Task, record_id, actor, lock=True))
    save(session, deleting=True)
    return Response(status_code=204)
