import argparse

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Department, Employee, User
from app.schemas import EmployeeCreate
from app.security import hash_password
from scripts.create_account import read_password


def main():
    parser = argparse.ArgumentParser(description="Создать первого администратора")
    parser.add_argument("username")
    parser.add_argument("email")
    parser.add_argument("last_name")
    parser.add_argument("first_name")
    parser.add_argument("phone")
    args = parser.parse_args()
    username = args.username.strip().lower()
    if not 1 <= len(username) <= 100:
        parser.error("Логин должен содержать от 1 до 100 символов")
    password_hash = hash_password(read_password(parser))
    try:
        with Session(engine) as session, session.begin():
            session.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
            if session.scalar(select(User.id).where(User.role_code == "admin", User.is_active.is_(True)).limit(1)):
                parser.error("Действующий администратор уже создан")
            department = session.scalar(select(Department).where(Department.code == "ADMIN"))
            if department is None:
                department = Department(code="ADMIN", name="Администрация")
                session.add(department)
                session.flush()
            employee = EmployeeCreate(
                department_id=department.id, first_name=args.first_name,
                last_name=args.last_name, email=args.email, phone=args.phone,
                position="Администратор",
            )
            session.add(User(employee=Employee(**employee.model_dump()), username=username,
                             role_code="admin", password_hash=password_hash))
    except IntegrityError:
        parser.error("Не удалось создать администратора. Проверьте уникальность логина и почты")
    except ValueError:
        parser.error("Проверьте значения полей сотрудника")
    print("Первый администратор создан")


if __name__ == "__main__":
    main()
