from typing import get_args

from fastapi import APIRouter
from sqlalchemy import select

from app.access import limit_scope
from app.api.controllers.auth import Actor, Database
from app.api.v1 import router as common
from app.models import Task
from app.schemas import StatusCode, TaskRead
from app.schemas.history import StatusEvent
from app.services.records import get_record
from app.validation import FilterId, RecordId

router = APIRouter()
router.include_router(common)


@router.get("/board", response_model=dict[StatusCode, list[TaskRead]], tags=["Доска"])
def board(session: Database, actor: Actor, department_id: FilterId | None = None):
    """Неархивные задачи в пределах прав пользователя, по колонкам статусов."""
    query = limit_scope(select(Task).where(Task.is_archived.is_(False)), Task, actor)
    if department_id is not None:
        query = query.where(Task.department_id == department_id)
    columns = {status: [] for status in get_args(StatusCode)}
    for task in session.scalars(query.order_by(Task.id)):
        columns[task.status_code].append(task)
    return columns


@router.get(
    "/tasks/{record_id}/history", response_model=list[StatusEvent], tags=["Доска"]
)
def history(record_id: RecordId, session: Database, actor: Actor):
    """События от создания задачи до последнего изменения статуса."""
    return get_record(session, Task, record_id, actor).history
