from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import User
from app.schemas import InputModel
from app.security import issue_token, token_subject, verify_password

Database = Annotated[Session, Depends(get_session)]
bearer = HTTPBearer(auto_error=False)
router = APIRouter(prefix="/auth", tags=["Учётные записи"])


class LoginRequest(InputModel):
    username: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class TokenRead(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserRead(BaseModel):
    id: int
    username: str
    employee_id: int
    department_id: int
    role_code: str


def unauthorized() -> HTTPException:
    return HTTPException(
        401,
        "Требуется действующая учётная запись",
        headers={"WWW-Authenticate": "Bearer"},
    )


def current_user(
    session: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise unauthorized()
    subject = token_subject(credentials.credentials)
    user = session.get(User, subject) if subject is not None else None
    if user is None or not user.is_active or not user.employee.is_active:
        raise unauthorized()
    require_role(user, "admin", "director", "department_head", "employee")
    return user


Actor = Annotated[User, Depends(current_user)]


def require_role(actor: User, *roles: str) -> None:
    if actor.role_code not in roles:
        raise HTTPException(403, "Недостаточно прав")


def admin_user(actor: Actor) -> User:
    require_role(actor, "admin")
    return actor


Admin = Annotated[User, Depends(admin_user)]


def manager_user(actor: Actor) -> User:
    require_role(actor, "admin", "director", "department_head")
    return actor


Manager = Annotated[User, Depends(manager_user)]


@router.post("/login", response_model=TokenRead)
def login(data: LoginRequest, session: Database, response: Response):
    user = session.scalar(
        select(User).where(func.lower(User.username) == data.username.lower())
    )
    password_ok = verify_password(
        data.password.get_secret_value(), user.password_hash if user else None
    )
    if (
        not password_ok
        or user is None
        or not user.is_active
        or not user.employee.is_active
    ):
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return TokenRead(access_token=issue_token(user.id))


@router.get("/me", response_model=UserRead)
def me(actor: Actor):
    return UserRead(
        id=actor.id,
        username=actor.username,
        employee_id=actor.employee_id,
        department_id=actor.employee.department_id,
        role_code=actor.role_code,
    )
