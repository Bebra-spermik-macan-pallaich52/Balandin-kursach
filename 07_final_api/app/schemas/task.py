from datetime import datetime

from pydantic import (
    AwareDatetime,
    StrictBool,
)

from .base import (
    Identifier,
    InputModel,
    PartialInput,
    Priority,
    ReadModel,
    StatusCode,
    TaskTitle,
)


class TaskFields(InputModel):
    department_id: Identifier
    title: TaskTitle
    description: str | None = None
    assignee_id: Identifier | None = None
    status_code: StatusCode = "new"
    priority: Priority = 2
    due_at: AwareDatetime | None = None
    is_archived: StrictBool = False


class TaskCreate(TaskFields):
    created_by_id: Identifier | None = None


class TaskReplace(TaskFields):
    changed_by_id: Identifier | None = None


class TaskUpdate(PartialInput):
    nullable_fields = {"description", "assignee_id", "due_at", "changed_by_id"}

    department_id: Identifier | None = None
    title: TaskTitle | None = None
    description: str | None = None
    assignee_id: Identifier | None = None
    status_code: StatusCode | None = None
    priority: Priority | None = None
    due_at: AwareDatetime | None = None
    is_archived: StrictBool | None = None
    changed_by_id: Identifier | None = None


class TaskRead(ReadModel):
    department_id: int
    title: str
    description: str | None
    assignee_id: int | None
    created_by_id: int
    status_code: str
    priority: int
    due_at: datetime | None
    completed_at: datetime | None
    completed_by_id: int | None
    is_archived: bool
    is_overdue: bool
