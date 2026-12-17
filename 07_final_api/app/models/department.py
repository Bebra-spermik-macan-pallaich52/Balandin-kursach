from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Employee, Task
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Department(TimestampMixin, Base):
    __tablename__ = "departments"
    __table_args__ = (
        sa.CheckConstraint("length(trim(name)) > 0", name="name_not_blank"),
        sa.CheckConstraint("length(trim(code)) > 0", name="code_not_blank"),
        {"comment": "Подразделения предприятия"},
    )
    id: Mapped[int] = mapped_column(
        sa.BigInteger,
        sa.Identity(),
        primary_key=True,
        comment="Идентификатор подразделения",
    )
    code: Mapped[str] = mapped_column(
        sa.String(20), unique=True, comment="Уникальный код"
    )
    name: Mapped[str] = mapped_column(
        sa.String(200), unique=True, comment="Название подразделения"
    )
    is_active: Mapped[bool] = mapped_column(
        server_default=sa.true(), comment="Действует ли отдел"
    )
    employees: Mapped[list["Employee"]] = relationship(
        back_populates="department", passive_deletes="all"
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="department", passive_deletes="all"
    )
