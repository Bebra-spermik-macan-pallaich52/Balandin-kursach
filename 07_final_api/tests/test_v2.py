def test_worker_board(client, worker, task, foreign_task):
    """TC_API_53. Только собственные задачи работника на доске."""
    response = client.get("/api/v2/board", headers=worker)
    assert response.status_code == 200
    assert response.json()["new"] == [task]


def test_department_board(client, head, closed_task, foreign_task, department_id):
    """TC_API_54. Завершённая задача отдела на доске."""
    response = client.get(
        "/api/v2/board", headers=head, params={"department_id": department_id}
    )
    assert response.status_code == 200
    assert response.json()["done"] == [closed_task]
    assert response.json()["new"] == []


def test_status_history(client, worker, closed_task, head_account):
    """TC_API_55. Последовательность смены статуса и автор."""
    response = client.get(f"/api/v2/tasks/{closed_task['id']}/history", headers=worker)
    assert response.status_code == 200
    assert response.json()[0]["to_status_code"] == "new"
    assert response.json()[1]["from_status_code"] == "new"
    assert response.json()[1]["to_status_code"] == "done"
    assert response.json()[1]["changed_by_id"] == head_account.id


def test_foreign_history(client, head, foreign_task):
    """TC_API_56. Закрытая история чужого отдела."""
    response = client.get(f"/api/v2/tasks/{foreign_task['id']}/history", headers=head)
    assert response.status_code == 404
    assert response.json()["detail"] == "Запись не найдена"


def test_v1_schema(client):
    """TC_API_57. Состав первой версии API."""
    response = client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/tasks" in response.json()["paths"]
    assert "/api/v2/board" not in response.json()["paths"]


def test_v2_schema(client):
    """TC_API_58. Состав второй версии API."""
    response = client.get("/api/v2/openapi.json")
    assert response.status_code == 200
    assert "/api/v2/board" in response.json()["paths"]
    assert "/api/v1/tasks" not in response.json()["paths"]
