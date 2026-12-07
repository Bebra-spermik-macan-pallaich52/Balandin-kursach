from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app
from app.models import Department, Employee, Task, User
from app.security import hash_password

PASSWORD = "Test account password"
ROOT = "/api/v1"


@pytest.fixture
def api(database, monkeypatch):
    def database_session():
        with Session(database[0], expire_on_commit=False) as session:
            yield session

    monkeypatch.setenv("JWT_SECRET", "test-signing-key-with-at-least-32-bytes")
    monkeypatch.setitem(app.dependency_overrides, get_session, database_session)
    accounts = {}
    password_hash = hash_password(PASSWORD)
    with Session(database[0], expire_on_commit=False) as session, session.begin():
        first = Department(code="FIRST", name="=1+1")
        second = Department(code="SECOND", name="Транспорт")
        session.add_all((first, second))
        for username, role, department, surname in (
            ("admin", "admin", first, "Орлов"),
            ("director", "director", second, "Смирнов"),
            ("head", "department_head", first, "Кузнецов"),
            ("worker", "employee", first, "Иванов"),
            ("other", "employee", second, "Иванов"),
        ):
            employee = Employee(department=department, last_name=surname, first_name="Иван",
                                position="Инженер", email=f"{username}@example.test", phone="123")
            user = User(employee=employee, username=username, role_code=role,
                        password_hash=password_hash)
            session.add(user)
            accounts[username] = user
        session.flush()

    with TestClient(app) as client:
        yield client, accounts, first.id, second.id


def headers(client, username):
    response = client.post(f"{ROOT}/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_login_is_required_and_accounts_are_rechecked(api, database):
    client, accounts, _, _ = api
    assert client.get(f"{ROOT}/tasks").status_code == 401
    assert client.post(f"{ROOT}/auth/login", json={"username": "worker", "password": "wrong"}).status_code == 401
    worker = headers(client, "WORKER")
    assert client.get(f"{ROOT}/auth/me", headers=worker).json()["role_code"] == "employee"
    with Session(database[0]) as session, session.begin():
        session.get(Employee, accounts["worker"].employee_id).is_active = False
    assert client.get(f"{ROOT}/tasks", headers=worker).status_code == 401


def test_task_scope_and_completion_audit(api, database):
    client, accounts, first, second = api
    head = headers(client, "head")
    director = headers(client, "director")
    worker = headers(client, "worker")
    payload = {"title": "Проверка", "department_id": first, "assignee_id": accounts["worker"].employee_id}
    url = f"{ROOT}/tasks"
    assert client.post(url, headers=worker, json=payload).status_code == 403
    assert client.post(url, headers=head, json=payload | {"department_id": second}).status_code == 403
    assert client.post(url, headers=head, json=payload | {"assignee_id": accounts["other"].employee_id}).status_code == 422
    assert client.post(url, headers=head, json=payload | {"created_by_id": accounts["admin"].id}).status_code == 422
    mine = client.post(url, headers=head, json=payload).json()
    assert mine["created_by_id"] == accounts["head"].id
    other = client.post(url, headers=director, json=payload | {
        "department_id": second, "assignee_id": accounts["other"].employee_id,
    }).json()
    assert [task["id"] for task in client.get(url, headers=worker).json()] == [mine["id"]]
    foreign_path = f"{url}/{other['id']}"
    assert client.get(foreign_path, headers=head).status_code == 404
    assert client.delete(foreign_path, headers=head).status_code == 404
    assert client.patch(foreign_path, headers=worker, json={"status_code": "in_progress"}).status_code == 404
    target = f"{url}/{mine['id']}"
    assert client.patch(target, headers=worker, json={"status_code": "done"}).status_code == 403
    assert client.patch(target, headers=worker, json={"status_code": "in_progress"}).status_code == 200
    completed = client.patch(target, headers=head, json={"status_code": "done"}).json()
    assert completed["completed_by_id"] == accounts["head"].id
    assert client.get(url, headers=head, params={"status_code": "done"}).json() == [completed]
    with Session(database[0]) as session, session.begin():
        task = session.get(Task, other["id"])
        task.created_at = datetime.now(timezone.utc) - timedelta(days=2)
        task.due_at = task.created_at + timedelta(days=1)
    assert [task["id"] for task in client.get(url, headers=director, params={"overdue": True}).json()] == [other["id"]]


def test_fuzzy_search_and_private_data(api):
    client, accounts, _, _ = api
    head, admin = headers(client, "head"), headers(client, "admin")
    employees = client.get(f"{ROOT}/employees", headers=head, params={"last_name": "ивонов"}).json()
    assert [item["id"] for item in employees] == [accounts["worker"].employee_id]
    path = f"{ROOT}/employees/{accounts['worker'].employee_id}"
    data = {"passport_series": "0000", "passport_number": "000001", "passport_issued_by": "Учебный",
            "passport_issued_on": "2021-01-02", "inn": "000000000001", "snils": "00000000001",
            "registration_address": "Учебный адрес"}
    assert client.put(f"{path}/personal-data", headers=head, json=data).status_code == 403
    assert client.put(f"{path}/personal-data", headers=admin, json=data).status_code == 200
    assert client.get(f"{path}/personal-data", headers=admin).json()["inn"] == data["inn"]
    assert client.get(f"{path}/personal-data", headers=head).status_code == 403
    assert "inn" not in client.get(path, headers=head).json()


def test_reports_have_data_and_respect_roles(api, database):
    client, accounts, first, second = api
    admin, head = headers(client, "admin"), headers(client, "head")
    worker = accounts["worker"]
    with Session(database[0]) as session, session.begin():
        session.add_all((
            Task(department_id=first, assignee_id=worker.employee_id, created_by_id=accounts["head"].id,
                 title="Выполнена", created_at=datetime(2026, 1, 25, tzinfo=timezone.utc),
                 status_code="done", completed_at=datetime(2026, 1, 27, tzinfo=timezone.utc),
                 completed_by_id=accounts["head"].id),
            Task(department_id=first, assignee_id=worker.employee_id, created_by_id=accounts["head"].id,
                 title="Назначена", created_at=datetime(2026, 1, 30, tzinfo=timezone.utc)),
            Task(department_id=first, assignee_id=worker.employee_id, created_by_id=accounts["head"].id,
                 title="На границе месяцев", created_at=datetime(2026, 1, 31, 19, tzinfo=timezone.utc)),
        ))
    reports = f"{ROOT}/reports"
    assert client.get(f"{reports}/headcount/xlsx", headers=head).status_code == 403
    assert client.get(f"{reports}/departments/{second}/tasks/xlsx?year=2026", headers=head).status_code == 403
    result = client.get(f"{reports}/headcount/xlsx", headers=admin)
    assert result.status_code == 200
    assert "attachment" in result.headers["content-disposition"]
    sheet = load_workbook(BytesIO(result.content)).active
    assert sheet["B3"].value == "=1+1" and sheet["B3"].data_type == "s"
    assert sheet["C5"].value == 5
    output = client.get(f"{reports}/departments/{first}/tasks/docx?year=2026&month=1", headers=head)
    assert output.status_code == 200
    rows = [[cell.text for cell in row.cells] for row in Document(BytesIO(output.content)).tables[0].rows]
    assert ["Иванов Иван", "2", "1", "50.0"] in rows
    yearly = client.get(f"{reports}/departments/{first}/tasks/xlsx?year=2026", headers=head)
    assert yearly.status_code == 200
    assert ("Иванов Иван", 3, 1, 33.33) in list(load_workbook(BytesIO(yearly.content)).active.values)
    progress = client.get(f"{reports}/employees/{worker.employee_id}/progress?year=2026", headers=head).json()
    assert len(progress) == 12
    assert progress[0] == {"month": 1, "assigned": 2, "completed": 1, "percent": 50.0}
    assert progress[1]["assigned"] == 1
    chart = client.get(f"{reports}/employees/{worker.employee_id}/progress.xlsx?year=2026", headers=head)
    assert chart.status_code == 200
    chart_sheet = load_workbook(BytesIO(chart.content)).active
    assert chart_sheet["D3"].value == 50
    assert len(chart_sheet._charts) == 1
