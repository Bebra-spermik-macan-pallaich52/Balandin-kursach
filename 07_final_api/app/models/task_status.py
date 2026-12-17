import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class TaskStatus(Base):
    __tablename__ = "task_statuses"
    __table_args__ = (
        sa.CheckConstraint("sort_order > 0", name="sort_order_positive"),
        {"comment": "Справочник колонок kanban-доски"},
    )
    code: Mapped[str] = mapped_column(
        sa.String(32), primary_key=True, comment="Код состояния"
    )
    name: Mapped[str] = mapped_column(
        sa.String(100), unique=True, comment="Название колонки"
    )
    sort_order: Mapped[int] = mapped_column(
        unique=True, comment="Порядок колонки на доске"
    )
