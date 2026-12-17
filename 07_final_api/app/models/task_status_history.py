from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Task, TaskStatus, User
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class TaskStatusHistory(Base):
    __tablename__ = "task_status_history"
    __table_args__ = (
        sa.CheckConstraint(
            "from_status_code IS NULL OR from_status_code <> to_status_code",
            name="status_changed",
        ),
        sa.Index("ix_task_status_history_task_changed", "task_id", "changed_at"),
        {
            "comment": "События смены состояния. Заполняются сервисом в транзакции изменения задачи"
        },
    )
    id: Mapped[int] = mapped_column(
        sa.BigInteger, sa.Identity(), primary_key=True, comment="Идентификатор события"
    )
    task_id: Mapped[int] = mapped_column(
        sa.ForeignKey("tasks.id", ondelete="CASCADE"),
        comment="Задача, состояние которой изменилось",
    )
    from_status_code: Mapped[str | None] = mapped_column(
        sa.ForeignKey("task_statuses.code", ondelete="RESTRICT"),
        comment="Предыдущее состояние; NULL при создании",
    )
    to_status_code: Mapped[str] = mapped_column(
        sa.ForeignKey("task_statuses.code", ondelete="RESTRICT"),
        comment="Новое состояние",
    )
    changed_by_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        comment="Пользователь, выполнивший действие",
    )
    changed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        comment="Время события",
    )
    comment: Mapped[str | None] = mapped_column(
        sa.Text, comment="Комментарий к изменению"
    )
    task: Mapped["Task"] = relationship(back_populates="history")
    from_status: Mapped["TaskStatus | None"] = relationship(
        foreign_keys=[from_status_code]
    )
    to_status: Mapped["TaskStatus"] = relationship(foreign_keys=[to_status_code])
    changed_by: Mapped["User"] = relationship()
