from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.database import get_session
from app.main import app
from app.models import Task, TaskStatusHistory, User


@pytest.fixture
def client(database):
    def override():
        with Session(database[0], expire_on_commit=False) as session:
            yield session

    def admin_actor():
        with Session(database[0]) as session:
            user_id = session.scalar(select(User.id).order_by(User.id).limit(1))
        return User(id=user_id, role_code="admin")

    app.dependency_overrides[get_session] = override
    app.dependency_overrides[current_user] = admin_actor
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def employee_payload(department_id):
    return {
        "department_id": department_id,
        "last_name": "Иванов",
        "first_name": "Иван",
        "middle_name": "Иванович",
        "position": "Мастер",
        "email": "ivanov@example.test",
        "phone": "+70000000011",
    }


def task_payload(sample):
    return {
        "department_id": sample[0].id,
        "title": "Проверить новый станок",
        "description": "Проверка перед запуском",
        "assignee_id": sample[2].id,
        "created_by_id": sample[3].id,
        "due_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
    }


def history(session, task_id):
    return session.scalars(
        select(TaskStatusHistory)
        .where(TaskStatusHistory.task_id == task_id)
        .order_by(TaskStatusHistory.id)
    ).all()


def test_department_crud_and_pagination(client):
    path = "/api/v1/departments"
    assert client.get(path).json() == []
    response = client.post(path, json={"code": " NEW ", "name": " Новый цех "})
    assert response.status_code == 201
    department = response.json()
    department_id = department["id"]
    assert department["code"] == "NEW"
    assert department["name"] == "Новый цех"
    assert department["is_active"] is True
    assert datetime.fromisoformat(department["created_at"]).tzinfo is not None
    assert client.get(f"{path}/{department_id}").json() == department
    second = client.post(path, json={"code": "SECOND", "name": "Второй цех"}).json()
    assert client.get(path, params={"offset": 1, "limit": 1}).json() == [second]
    assert client.get(path, params={"offset": 2}).json() == []
    response = client.patch(f"{path}/{department_id}", json={"is_active": False})
    assert response.status_code == 200
    assert response.json()["name"] == "Новый цех"
    assert response.json()["is_active"] is False
    response = client.put(
        f"{path}/{department_id}", json={"code": "REPLACED", "name": "Обновлённый цех"}
    )
    assert response.status_code == 200
    assert response.json()["code"] == "REPLACED"
    assert response.json()["is_active"] is True
    response = client.delete(f"{path}/{department_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"{path}/{department_id}").status_code == 404


def test_employee_crud_public_fields_and_transfer(client, sample):
    path = "/api/v1/employees"
    payload = employee_payload(sample[0].id)
    response = client.post(path, json=payload)
    assert response.status_code == 201
    employee = response.json()
    employee_id = employee["id"]
    assert employee["is_active"] is True
    assert set(employee) == set(payload) | {"id", "is_active", "created_at", "updated_at"}
    assert client.get(f"{path}/{employee_id}").json() == employee
    assert employee in client.get(path).json()
    response = client.patch(
        f"{path}/{employee_id}",
        json={"department_id": sample[1].id, "middle_name": None, "is_active": False},
    )
    assert response.status_code == 200
    assert response.json()["department_id"] == sample[1].id
    assert response.json()["middle_name"] is None
    assert response.json()["email"] == payload["email"]
    payload.pop("middle_name")
    payload["first_name"] = "Пётр"
    response = client.put(f"{path}/{employee_id}", json=payload)
    assert response.status_code == 200
    assert response.json()["first_name"] == "Пётр"
    assert response.json()["is_active"] is True
    assert response.json()["middle_name"] is None
    assert client.delete(f"{path}/{employee_id}").status_code == 204
    assert client.get(f"{path}/{employee_id}").status_code == 404


def test_task_crud_completion_reopen_and_history(client, sample, session):
    path = "/api/v1/tasks"
    payload = task_payload(sample)
    response = client.post(path, json=payload)
    assert response.status_code == 201
    task = response.json()
    task_id = task["id"]
    assert task["status_code"] == "new"
    assert task["priority"] == 2
    assert task["is_overdue"] is False
    assert task["completed_at"] is None
    assert task["completed_by_id"] is None
    assert datetime.fromisoformat(task["updated_at"]) >= datetime.fromisoformat(task["created_at"])
    assert client.get(f"{path}/{task_id}").json() == task
    assert task in client.get(path).json()
    events = history(session, task_id)
    assert [(event.from_status_code, event.to_status_code) for event in events] == [(None, "new")]
    assert events[0].changed_by_id == sample[3].id
    response = client.patch(
        f"{path}/{task_id}", json={"status_code": "done", "changed_by_id": sample[3].id}
    )
    assert response.status_code == 200
    completed = response.json()
    assert completed["completed_by_id"] == sample[3].id
    assert datetime.fromisoformat(completed["completed_at"]) >= datetime.fromisoformat(
        task["created_at"]
    )
    assert completed["is_overdue"] is False
    assert datetime.fromisoformat(completed["updated_at"]) >= datetime.fromisoformat(
        completed["created_at"]
    )
    response = client.patch(f"{path}/{task_id}", json={"title": "Станок проверен"})
    assert response.status_code == 200
    assert response.json()["completed_at"] == completed["completed_at"]
    assert len(history(session, task_id)) == 2
    response = client.patch(
        f"{path}/{task_id}",
        json={"status_code": "in_progress", "changed_by_id": sample[3].id, "due_at": None},
    )
    assert response.status_code == 200
    assert response.json()["completed_at"] is None
    assert response.json()["completed_by_id"] is None
    assert response.json()["due_at"] is None
    replacement = {
        "department_id": sample[1].id,
        "title": "Повторная проверка",
        "status_code": "cancelled",
        "changed_by_id": sample[3].id,
    }
    response = client.put(f"{path}/{task_id}", json=replacement)
    assert response.status_code == 200
    assert response.json()["department_id"] == sample[1].id
    assert response.json()["created_by_id"] == sample[3].id
    assert response.json()["assignee_id"] is None
    assert response.json()["description"] is None
    assert datetime.fromisoformat(response.json()["updated_at"]) >= datetime.fromisoformat(
        task["created_at"]
    )
    assert [(event.from_status_code, event.to_status_code) for event in history(session, task_id)] == [
        (None, "new"),
        ("new", "done"),
        ("done", "in_progress"),
        ("in_progress", "cancelled"),
    ]
    assert client.delete(f"{path}/{task_id}").status_code == 204
    assert client.get(f"{path}/{task_id}").status_code == 404
    assert history(session, task_id) == []


def test_create_completed_task(client, sample, session):
    payload = task_payload(sample) | {"status_code": "done"}
    response = client.post("/api/v1/tasks", json=payload)
    assert response.status_code == 201
    task = response.json()
    assert task["completed_by_id"] == sample[3].id
    assert task["completed_at"] is not None
    assert history(session, task["id"])[0].to_status_code == "done"


@pytest.mark.parametrize("resource", ["departments", "employees", "tasks"])
def test_missing_resources_and_invalid_pagination(client, resource):
    path = f"/api/v1/{resource}"
    assert client.get(f"{path}/999999999").status_code == 404
    assert client.patch(f"{path}/999999999", json={}).status_code == 404
    assert client.delete(f"{path}/999999999").status_code == 404
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert client.get(path, params=params).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"code": " ", "name": "Цех"},
        {"code": "X" * 21, "name": "Цех"},
        {"code": "TEST", "name": None},
        {"code": "TEST", "name": "Цех", "id": 100},
    ],
)
def test_invalid_department_input(client, payload):
    assert client.post("/api/v1/departments", json=payload).status_code == 422
    assert client.get("/api/v1/departments").json() == []


@pytest.mark.parametrize(
    "changes",
    [
        {"last_name": " "},
        {"email": "broken-email"},
        {"phone": "1" * 31},
        {"department_id": 0},
        {"department_id": 999999999},
        {"position": None},
    ],
)
def test_invalid_employee_input(client, sample, changes):
    payload = employee_payload(sample[0].id) | changes
    assert client.post("/api/v1/employees", json=payload).status_code == 422
    assert len(client.get("/api/v1/employees").json()) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"title": " "},
        {"priority": 0},
        {"priority": 5},
        {"priority": True},
        {"status_code": "unknown"},
        {"due_at": "2000-01-01T00:00:00+00:00"},
        {"due_at": "2100-01-01T00:00:00"},
        {"created_by_id": 999999999},
        {"department_id": 999999999},
        {"assignee_id": 999999999},
        {"status_code": "done", "assignee_id": None},
    ],
)
def test_invalid_task_creation_is_atomic(client, sample, session, changes):
    payload = task_payload(sample) | changes
    assert client.post("/api/v1/tasks", json=payload).status_code == 422
    assert session.scalar(select(func.count()).select_from(Task)) == 1
    assert session.scalar(select(func.count()).select_from(TaskStatusHistory)) == 0


def test_department_conflict_rolls_back_and_delete_restriction(client, sample):
    path = f"/api/v1/departments/{sample[0].id}"
    response = client.patch(path, json={"code": sample[1].code, "name": "Не сохранится"})
    assert response.status_code == 409
    assert "sqlalchemy" not in response.text.lower()
    unchanged = client.get(path).json()
    assert unchanged["code"] == sample[0].code
    assert unchanged["name"] == sample[0].name
    assert client.patch(path, json={"name": "Новое название"}).status_code == 200
    assert client.delete(path).status_code == 409
    assert client.get(path).status_code == 200
    assert client.post(
        "/api/v1/departments", json={"code": sample[0].code, "name": "Дублирующий код"}
    ).status_code == 409


def test_employee_conflicts_and_foreign_key_updates(client, sample):
    payload = employee_payload(sample[0].id) | {"email": sample[2].email.upper()}
    assert client.post("/api/v1/employees", json=payload).status_code == 409
    path = f"/api/v1/employees/{sample[2].id}"
    assert client.patch(path, json={"department_id": 999999999}).status_code == 422
    assert client.get(path).json()["department_id"] == sample[0].id
    assert client.patch(path, json={"first_name": None}).status_code == 422
    assert client.patch(path, json={"is_active": False}).status_code == 200
    assert client.delete(path).status_code == 409
    assert client.get(path).status_code == 200


def test_task_invalid_changes_preserve_task_and_history(client, sample, session):
    task = client.post("/api/v1/tasks", json=task_payload(sample)).json()
    path = f"/api/v1/tasks/{task['id']}"
    invalid_updates = [
        {"status_code": "in_progress", "changed_by_id": 999999999},
        {"status_code": "done", "changed_by_id": sample[3].id, "assignee_id": None},
        {"due_at": "2000-01-01T00:00:00+00:00"},
        {"assignee_id": 999999999},
        {"created_by_id": sample[3].id},
        {"title": None},
    ]
    for update in invalid_updates:
        assert client.patch(path, json=update).status_code == 422
        assert client.get(path).json() == task
        assert len(history(session, task["id"])) == 1
    assert client.patch(path, json={"description": None, "assignee_id": None}).status_code == 200
    updated = client.get(path).json()
    assert updated["description"] is None
    assert updated["assignee_id"] is None
    assert updated["title"] == task["title"]


def test_put_requires_full_resource_fields(client, sample):
    for resource, identifier in (
        ("departments", sample[0].id),
        ("employees", sample[2].id),
        ("tasks", sample[4].id),
    ):
        assert client.put(f"/api/v1/{resource}/{identifier}", json={}).status_code == 422


@pytest.mark.parametrize(
    "resource,field,value,sample_index",
    [
        ("departments", "name", "Новый\x00цех", 0),
        ("employees", "phone", "+7000\x00000000", 2),
        ("employees", "email", "ivan\x00ov@example.test", 2),
        ("tasks", "description", "Проверить\x00оборудование", 4),
    ],
)
def test_zero_byte_strings_are_rejected_without_changes(
    client, sample, session, resource, field, value, sample_index
):
    path = f"/api/v1/{resource}"
    payloads = {
        "departments": {"code": "NEW", "name": "Новый цех"},
        "employees": employee_payload(sample[0].id),
        "tasks": task_payload(sample),
    }
    payload = payloads[resource] | {field: value}
    before = client.get(path).json()
    history_count = session.scalar(select(func.count()).select_from(TaskStatusHistory))
    assert client.post(path, json=payload).status_code == 422
    assert client.get(path).json() == before
    item_path = f"{path}/{sample[sample_index].id}"
    assert client.patch(item_path, json={field: value}).status_code == 422
    assert client.get(path).json() == before
    replacement = {key: item for key, item in payload.items() if key != "created_by_id"}
    assert client.put(item_path, json=replacement).status_code == 422
    assert client.get(path).json() == before
    assert session.scalar(select(func.count()).select_from(TaskStatusHistory)) == history_count
