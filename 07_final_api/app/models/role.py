from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import User
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = {"comment": "Роли пользователей из технического задания"}
    code: Mapped[str] = mapped_column(
        sa.String(32), primary_key=True, comment="Код роли"
    )
    name: Mapped[str] = mapped_column(
        sa.String(100), unique=True, comment="Название роли"
    )
    users: Mapped[list["User"]] = relationship(
        back_populates="role", passive_deletes="all"
    )
