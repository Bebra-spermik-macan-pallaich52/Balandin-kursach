from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select

from app.access import check_department, limit_scope
from app.api.controllers.auth import Actor, Database, Manager
from app.core.journal import record_status
from app.models import (
    Department,
    Employee,
    Task,
)
from app.schemas import (
    StatusCode,
    TaskCreate,
    TaskRead,
    TaskReplace,
    TaskUpdate,
)
from app.services.records import get_record, require_reference, save
from app.validation import FilterId, Limit, Offset, RecordId

router = APIRouter()


def validate_task(session, fields, actor, task=None):
    department = fields.get(
        "department_id", task.department_id if task is not None else None
    )
    if actor.role_code != "employee":
        check_department(actor, department)
    require_reference(session, Department, fields.get("department_id"), "department_id")
    assignee = fields.get("assignee_id", task.assignee_id if task is not None else None)
    if assignee is not None and (
        task is None or (department, assignee) != (task.department_id, task.assignee_id)
    ):
        assigned_employee = session.get(
            Employee, assignee, with_for_update={"read": True}
        )
        if (
            assigned_employee is None
            or assigned_employee.department_id != department
            or not assigned_employee.is_active
        ):
            raise HTTPException(
                422,
                "Исполнитель должен быть действующим сотрудником подразделения задачи",
            )
    created_at = (
        task.created_at if task is not None else session.scalar(select(func.now()))
    )
    due_at = fields.get("due_at", task.due_at if task is not None else None)
    if due_at is not None and due_at < created_at:
        raise HTTPException(
            status_code=422, detail="due_at: срок не может быть раньше создания задачи"
        )
    status = fields.get("status_code", task.status_code if task is not None else "new")
    if status == "done" and assignee is None:
        raise HTTPException(
            status_code=422, detail="Для выполненной задачи нужен assignee_id"
        )
    return created_at


@router.get("/tasks", response_model=list[TaskRead], tags=["Задачи"])
def list_tasks(
    session: Database,
    actor: Actor,
    offset: Offset = 0,
    limit: Limit = 100,
    status_code: StatusCode | None = None,
    overdue: bool | None = None,
    department_id: FilterId | None = None,
    assignee_id: FilterId | None = None,
    archived: bool | None = None,
):
    statement = limit_scope(select(Task), Task, actor)
    for column, value in (
        (Task.status_code, status_code),
        (Task.is_overdue, overdue),
        (Task.department_id, department_id),
        (Task.assignee_id, assignee_id),
        (Task.is_archived, archived),
    ):
        if value is not None:
            statement = statement.where(column == value)
    return session.scalars(
        statement.order_by(Task.id).offset(offset).limit(limit)
    ).all()


def check_actor_id(requested_id, actor):
    if requested_id is not None and requested_id != actor.id:
        raise HTTPException(
            422, "Идентификатор действия должен совпадать с учётной записью"
        )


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
        if (
            fields != {"status_code": "in_progress"}
            or task.status_code != "new"
            or task.is_archived
        ):
            raise HTTPException(
                403, "Работник может только взять свою назначенную задачу в работу"
            )
    validate_task(session, fields, actor, task)
    previous_status = task.status_code
    for field, value in fields.items():
        setattr(task, field, value)
    if task.status_code != previous_status:
        record_status(session, task, previous_status, actor.id)
    return save(session, task)


@router.put("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def replace_task(
    record_id: RecordId, data: TaskReplace, session: Database, actor: Manager
):
    return change_task(record_id, data, session, actor, partial=False)


@router.patch("/tasks/{record_id}", response_model=TaskRead, tags=["Задачи"])
def update_task(record_id: RecordId, data: TaskUpdate, session: Database, actor: Actor):
    return change_task(record_id, data, session, actor, partial=True)


@router.delete("/tasks/{record_id}", status_code=204, tags=["Задачи"])
def delete_task(record_id: RecordId, session: Database, actor: Manager):
    session.delete(get_record(session, Task, record_id, actor, lock=True))
    save(session, deleting=True)
    return Response(status_code=204)
