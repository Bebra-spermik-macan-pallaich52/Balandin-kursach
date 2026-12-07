import argparse
from getpass import getpass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Employee, User
from app.security import hash_password


def read_password(parser):
    password = getpass("Пароль (12–128 символов): ")
    if not 12 <= len(password) <= 128 or password != getpass("Повторите пароль: "):
        parser.error("Проверьте длину и совпадение паролей")
    return password


def main():
    parser = argparse.ArgumentParser(description="Создать учётную запись для сотрудника")
    parser.add_argument("employee_id", type=int)
    parser.add_argument("username")
    parser.add_argument("--role", required=True, choices=("admin", "director", "department_head", "employee"))
    args = parser.parse_args()
    username = args.username.strip().lower()
    if not 0 < args.employee_id <= 9223372036854775807 or not 1 <= len(username) <= 100:
        parser.error("Проверьте идентификатор сотрудника и длину логина")
    password = read_password(parser)
    try:
        with Session(engine) as session, session.begin():
            employee = session.get(Employee, args.employee_id)
            if employee is None or not employee.is_active:
                parser.error("Нужен существующий действующий сотрудник")
            existing = session.scalar(select(User.id).where(
                (User.employee_id == employee.id) | (func.lower(User.username) == username)
            ))
            if existing is not None:
                parser.error("Логин или сотрудник уже связан с учётной записью")
            session.add(User(employee_id=employee.id, username=username,
                             role_code=args.role, password_hash=hash_password(password)))
    except IntegrityError:
        parser.error("Логин или сотрудник уже связан с учётной записью")
    print("Учётная запись создана")


if __name__ == "__main__":
    main()
