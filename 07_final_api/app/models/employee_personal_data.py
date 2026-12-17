from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Employee
from datetime import date

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class EmployeePersonalData(Base):
    __tablename__ = "employee_personal_data"
    __table_args__ = (
        sa.CheckConstraint(
            "passport_series ~ '^[0-9]{4}$'", name="passport_series_format"
        ),
        sa.CheckConstraint(
            "passport_number ~ '^[0-9]{6}$'", name="passport_number_format"
        ),
        sa.CheckConstraint("inn ~ '^[0-9]{12}$'", name="inn_format"),
        sa.CheckConstraint("snils ~ '^[0-9]{11}$'", name="snils_format"),
        sa.CheckConstraint(
            "length(trim(passport_issued_by)) > 0", name="issuer_not_blank"
        ),
        sa.CheckConstraint(
            "length(trim(registration_address)) > 0", name="address_not_blank"
        ),
        sa.UniqueConstraint(
            "passport_series", "passport_number", name="uq_employee_passport"
        ),
        {
            "comment": "Кадровые персональные данные, отдельные от публичной карточки сотрудника"
        },
    )
    employee_id: Mapped[int] = mapped_column(
        sa.ForeignKey("employees.id", ondelete="CASCADE"),
        primary_key=True,
        comment="Идентификатор сотрудника; связь 1:0..1",
    )
    passport_series: Mapped[str] = mapped_column(
        sa.String(4), comment="Серия паспорта, 4 цифры"
    )
    passport_number: Mapped[str] = mapped_column(
        sa.String(6), comment="Номер паспорта, 6 цифр"
    )
    passport_issued_by: Mapped[str] = mapped_column(
        sa.String(500), comment="Кем выдан паспорт"
    )
    passport_issued_on: Mapped[date] = mapped_column(comment="Дата выдачи паспорта")
    inn: Mapped[str] = mapped_column(
        sa.String(12), unique=True, comment="ИНН физлица, 12 цифр"
    )
    snils: Mapped[str] = mapped_column(
        sa.String(11), unique=True, comment="СНИЛС без разделителей"
    )
    registration_address: Mapped[str] = mapped_column(
        sa.String(500), comment="Адрес регистрации"
    )
    employee: Mapped["Employee"] = relationship(back_populates="personal_data")
