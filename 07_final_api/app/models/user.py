from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Employee, Role
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        sa.CheckConstraint("length(trim(username)) > 0", name="username_not_blank"),
        sa.CheckConstraint(
            "length(trim(password_hash)) > 0", name="password_hash_not_blank"
        ),
        sa.Index(
            "uq_users_username_lower", sa.func.lower(sa.column("username")), unique=True
        ),
        {
            "comment": "Учетные записи. Только хеш пароля, авторизация реализуется позднее"
        },
    )
    id: Mapped[int] = mapped_column(
        sa.BigInteger,
        sa.Identity(),
        primary_key=True,
        comment="Идентификатор учетной записи",
    )
    employee_id: Mapped[int] = mapped_column(
        sa.ForeignKey("employees.id", ondelete="RESTRICT"),
        unique=True,
        comment="Сотрудник; одна учетная запись на сотрудника",
    )
    role_code: Mapped[str] = mapped_column(
        sa.ForeignKey("roles.code", ondelete="RESTRICT"),
        server_default="employee",
        index=True,
        comment="Одна из четырех ролей ТЗ",
    )
    username: Mapped[str] = mapped_column(
        sa.String(100), comment="Логин без учета регистра"
    )
    password_hash: Mapped[str] = mapped_column(
        sa.String(255), comment="Самоописываемый хеш пароля"
    )
    is_active: Mapped[bool] = mapped_column(
        server_default=sa.true(), comment="Разрешен ли вход"
    )
    employee: Mapped["Employee"] = relationship(back_populates="user")
    role: Mapped["Role"] = relationship(back_populates="users")
