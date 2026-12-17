from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Department, EmployeePersonalData, Task, User
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        sa.CheckConstraint("length(trim(last_name)) > 0", name="last_name_not_blank"),
        sa.CheckConstraint("length(trim(first_name)) > 0", name="first_name_not_blank"),
        sa.CheckConstraint("length(trim(position)) > 0", name="position_not_blank"),
        sa.CheckConstraint("length(trim(phone)) > 0", name="phone_not_blank"),
        sa.CheckConstraint(
            "email ~ '^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$'",
            name="email_format",
        ),
        sa.Index(
            "uq_employees_email_lower", sa.func.lower(sa.column("email")), unique=True
        ),
        sa.Index("ix_employees_last_name_lower", sa.func.lower(sa.column("last_name"))),
        {"comment": "Сотрудники и их текущее подразделение"},
    )
    id: Mapped[int] = mapped_column(
        sa.BigInteger,
        sa.Identity(),
        primary_key=True,
        comment="Идентификатор сотрудника",
    )
    department_id: Mapped[int] = mapped_column(
        sa.ForeignKey("departments.id", ondelete="RESTRICT"),
        index=True,
        comment="Текущее подразделение сотрудника",
    )
    last_name: Mapped[str] = mapped_column(sa.String(100), comment="Фамилия")
    first_name: Mapped[str] = mapped_column(sa.String(100), comment="Имя")
    middle_name: Mapped[str | None] = mapped_column(
        sa.String(100), comment="Отчество при наличии"
    )
    position: Mapped[str] = mapped_column(sa.String(150), comment="Должность")
    email: Mapped[str] = mapped_column(sa.String(254), comment="Электронная почта")
    phone: Mapped[str] = mapped_column(sa.String(30), comment="Контактный телефон")
    is_active: Mapped[bool] = mapped_column(
        server_default=sa.true(), comment="Работает ли сотрудник"
    )
    department: Mapped["Department"] = relationship(back_populates="employees")
    personal_data: Mapped["EmployeePersonalData | None"] = relationship(
        back_populates="employee", cascade="all, delete-orphan", passive_deletes=True
    )
    user: Mapped["User | None"] = relationship(
        back_populates="employee", passive_deletes="all"
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="assignee",
        foreign_keys="Task.assignee_id",
        passive_deletes="all",
    )
