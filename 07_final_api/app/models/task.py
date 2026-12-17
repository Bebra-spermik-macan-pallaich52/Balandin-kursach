from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Department, Employee, TaskStatus, TaskStatusHistory, User
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        sa.CheckConstraint("length(trim(title)) > 0", name="title_not_blank"),
        sa.CheckConstraint("priority BETWEEN 1 AND 4", name="priority_range"),
        sa.CheckConstraint(
            "due_at IS NULL OR due_at >= created_at", name="due_after_creation"
        ),
        sa.CheckConstraint(
            "(status_code = 'done' AND completed_at IS NOT NULL AND completed_by_id IS NOT NULL AND assignee_id IS NOT NULL) OR (status_code <> 'done' AND completed_at IS NULL AND completed_by_id IS NULL)",
            name="completion_consistent",
        ),
        sa.CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="completion_after_creation",
        ),
        sa.Index("ix_tasks_department_status", "department_id", "status_code"),
        sa.Index("ix_tasks_assignee_due", "assignee_id", "due_at"),
        sa.Index("ix_tasks_completed_at", "completed_at"),
        {"comment": "Производственные задачи; один ответственный исполнитель"},
    )
    id: Mapped[int] = mapped_column(
        sa.BigInteger, sa.Identity(), primary_key=True, comment="Идентификатор задачи"
    )
    department_id: Mapped[int] = mapped_column(
        sa.ForeignKey("departments.id", ondelete="RESTRICT"),
        comment="Подразделение задачи",
    )
    title: Mapped[str] = mapped_column(sa.String(250), comment="Заголовок задачи")
    description: Mapped[str | None] = mapped_column(
        sa.Text, comment="Подробное описание"
    )
    assignee_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("employees.id", ondelete="RESTRICT"),
        comment="Ответственный исполнитель задачи",
    )
    created_by_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        comment="Учетная запись постановщика задачи",
    )
    status_code: Mapped[str] = mapped_column(
        sa.ForeignKey("task_statuses.code", ondelete="RESTRICT"),
        server_default="new",
        comment="Текущее состояние kanban-карточки",
    )
    priority: Mapped[int] = mapped_column(
        sa.SmallInteger,
        server_default="2",
        comment="Приоритет: 1 низкий, 2 обычный, 3 высокий, 4 срочный",
    )
    due_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), comment="Плановый срок выполнения"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), comment="Фактическое время выполнения"
    )
    completed_by_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        comment="Пользователь, подтвердивший выполнение",
    )
    is_archived: Mapped[bool] = mapped_column(
        server_default=sa.false(), comment="Скрыта ли карточка с рабочей доски"
    )
    department: Mapped["Department"] = relationship(back_populates="tasks")
    assignee: Mapped["Employee | None"] = relationship(
        back_populates="tasks", foreign_keys=[assignee_id]
    )
    creator: Mapped["User"] = relationship(foreign_keys=[created_by_id])
    completer: Mapped["User | None"] = relationship(foreign_keys=[completed_by_id])
    status: Mapped["TaskStatus"] = relationship()
    history: Mapped[list["TaskStatusHistory"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="(TaskStatusHistory.changed_at, TaskStatusHistory.id)",
    )

    @hybrid_property
    def is_overdue(self) -> bool:
        return (
            self.due_at is not None
            and self.due_at < datetime.now(timezone.utc)
            and (self.status_code not in {"done", "cancelled"})
        )

    @is_overdue.inplace.expression
    @classmethod
    def _is_overdue_expression(cls):
        return sa.and_(
            cls.due_at.is_not(None),
            cls.due_at < sa.func.now(),
            cls.status_code.not_in(("done", "cancelled")),
        )
