from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from string import ascii_lowercase
from secrets import choice, randbelow, token_hex, token_urlsafe
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app
from app.models import Department, Employee, Task, User
from app.security import hash_password
from tests.support import prepared_database


def department_data():
    return {"code": token_hex(5), "name": token_hex(10)}


def random_word():
    return "".join(choice(ascii_lowercase) for _ in range(12)).capitalize()


def employee_data(department_id):
    return {
        "department_id": department_id, "last_name": random_word(),
        "first_name": random_word(), "position": random_word(),
        "email": f"{token_hex(8)}@example.test", "phone": digits(11),
    }


def digits(length):
    return str(randbelow(10 ** length)).zfill(length)


@dataclass
class Account:
    credentials: dict
    id: int
    employee_id: int
    department_id: int


@pytest.fixture
def database():
    with prepared_database() as engine:
        yield engine


@pytest.fixture
def isolated_app(database, monkeypatch):
    def isolated_session():
        with Session(database, expire_on_commit=False) as session:
            yield session

    monkeypatch.setenv("JWT_SECRET", token_urlsafe(48))
    monkeypatch.setitem(app.dependency_overrides, get_session, isolated_session)


@pytest.fixture
def client(isolated_app):
    with TestClient(app) as api:
        yield api


@pytest.fixture
def department_id(database):
    with Session(database) as session, session.begin():
        department = Department(**department_data())
        session.add(department)
        session.flush()
        return department.id


@pytest.fixture
def make_account(database):
    def create(role, department_id):
        credentials = {"username": token_hex(8), "password": token_urlsafe(24)}
        with Session(database) as session, session.begin():
            user = User(employee=Employee(**employee_data(department_id)), role_code=role,
                        username=credentials["username"], password_hash=hash_password(credentials["password"]))
            session.add(user)
            session.flush()
            return Account(credentials, user.id, user.employee_id, department_id)
    return create


@pytest.fixture
def admin_account(make_account, department_id):
    return make_account("admin", department_id)


@pytest.fixture
def head_account(make_account, department_id):
    return make_account("department_head", department_id)


@pytest.fixture
def worker_account(make_account, department_id):
    return make_account("employee", department_id)


def login(client, account):
    response = client.post("/api/v1/auth/login", json=account.credentials)
    response.raise_for_status()
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture
def admin(client, admin_account):
    return login(client, admin_account)


@pytest.fixture
def head(client, head_account):
    return login(client, head_account)


@pytest.fixture
def worker(client, worker_account):
    return login(client, worker_account)


@pytest.fixture
def director(client, make_account, department_id):
    return login(client, make_account("director", department_id))


@pytest.fixture
def new_department():
    return department_data()


@pytest.fixture
def department(client, admin, new_department):
    response = client.post("/api/v1/departments", headers=admin, json=new_department)
    return response.raise_for_status().json()


@pytest.fixture
def new_employee(department_id):
    return employee_data(department_id)


@pytest.fixture
def employee(client, admin, new_employee):
    response = client.post("/api/v1/employees", headers=admin, json=new_employee)
    return response.raise_for_status().json()


@pytest.fixture
def new_task(department_id, worker_account):
    return {"department_id": department_id, "assignee_id": worker_account.employee_id, "title": token_hex(10)}


@pytest.fixture
def task(client, head, new_task):
    response = client.post("/api/v1/tasks", headers=head, json=new_task)
    return response.raise_for_status().json()


@pytest.fixture
def foreign_task(client, admin, department):
    data = {"department_id": department["id"], "title": token_hex(10)}
    return client.post("/api/v1/tasks", headers=admin, json=data).raise_for_status().json()


@pytest.fixture
def details():
    return {
        "passport_series": digits(4), "passport_number": digits(6), "inn": digits(12),
        "snils": digits(11), "passport_issued_by": token_hex(8), "registration_address": token_hex(12),
        "passport_issued_on": (date.today() - timedelta(days=randbelow(3650) + 1)).isoformat(),
    }


@pytest.fixture
def private_path(client, admin, employee, details):
    path = f"/api/v1/employees/{employee['id']}/personal-data"
    client.put(path, headers=admin, json=details).raise_for_status()
    return path


@pytest.fixture
def closed_task(client, head, task):
    response = client.patch(f"/api/v1/tasks/{task['id']}", headers=head, json={"status_code": "done"})
    return response.raise_for_status().json()


@pytest.fixture
def report_date(database, head_account, worker_account):
    zone = ZoneInfo("Asia/Yekaterinburg")
    start = datetime.now(zone).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    previous = start - timedelta(days=1)
    assignment = {"department_id": head_account.department_id, "assignee_id": worker_account.employee_id,
                  "created_by_id": head_account.id}
    with Session(database) as session, session.begin():
        session.add_all((
            Task(**assignment, title=token_hex(8), created_at=previous, status_code="done",
                 completed_by_id=head_account.id, completed_at=previous + timedelta(hours=2)),
            Task(**assignment, title=token_hex(8), created_at=start - timedelta(seconds=1)),
            Task(**assignment, title=token_hex(8), created_at=start),
        ))
    return previous


@pytest.fixture
def overdue_task(database, head_account, worker_account):
    past = datetime.now(timezone.utc) - timedelta(days=2)
    with Session(database) as session, session.begin():
        task = Task(title=token_hex(10), department_id=head_account.department_id,
                    created_by_id=head_account.id, assignee_id=worker_account.employee_id,
                    created_at=past, due_at=past + timedelta(days=1))
        session.add(task)
        session.flush()
        return task.id


@pytest.fixture
def department_update():
    return department_data()


@pytest.fixture
def replacement_employee(department_id):
    return employee_data(department_id)


@pytest.fixture
def replacement_task(new_task):
    return new_task | {"title": token_hex(10)}


@pytest.fixture
def surname_query(employee):
    return employee["last_name"][:-1] + "я"


@pytest.fixture
def disabled_worker(client, admin, worker, worker_account):
    client.patch(f"/api/v1/employees/{worker_account.employee_id}", headers=admin,
                 json={"is_active": False}).raise_for_status()
    return worker


@pytest.fixture
def deleted_task(client, head, task):
    client.delete(f"/api/v1/tasks/{task['id']}", headers=head).raise_for_status()
    return task["id"]


@pytest.fixture
def invalid_names(new_employee):
    return new_employee | {
        "last_name": new_employee["last_name"] + digits(2),
        "first_name": digits(5),
        "middle_name": random_word() + "-",
    }


@pytest.fixture
def invalid_contacts(replacement_employee):
    return replacement_employee | {
        "phone": digits(9),
        "email": token_hex(6) + ".." + replacement_employee["email"],
    }


@pytest.fixture
def invalid_position():
    return {"position": digits(8)}
