def test_create_department(client, admin, new_department):
    """TC_API_08. Создание подразделения."""
    response = client.post("/api/v1/departments", headers=admin, json=new_department)
    assert response.status_code == 201
    assert response.json()["name"] == new_department["name"]
    assert response.json()["code"] == new_department["code"]


def test_get_department(client, admin, department):
    """TC_API_09. Чтение подразделения по ID."""
    response = client.get(f"/api/v1/departments/{department['id']}", headers=admin)
    assert response.status_code == 200
    assert response.json() == department


def test_page_departments(client, admin, department):
    """TC_API_10. Постраничный список отделов."""
    response = client.get("/api/v1/departments", headers=admin, params={"offset": 1, "limit": 1})
    assert response.status_code == 200
    assert response.json() == [department]


def test_replace_department(client, admin, department, department_update):
    """TC_API_11. Полная замена подразделения."""
    response = client.put(f"/api/v1/departments/{department['id']}", headers=admin, json=department_update)
    assert response.status_code == 200
    assert response.json()["code"] == department_update["code"]
    assert response.json()["name"] == department_update["name"]


def test_patch_department(client, admin, department):
    """TC_API_12. Отключение подразделения."""
    response = client.patch(f"/api/v1/departments/{department['id']}", headers=admin, json={"is_active": False})
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert response.json()["name"] == department["name"]


def test_delete_department(client, admin, department):
    """TC_API_13. Удаление свободного подразделения."""
    response = client.delete(f"/api/v1/departments/{department['id']}", headers=admin)
    assert response.status_code == 204
    assert response.content == b""


def test_department_conflict(client, admin, department, new_department):
    """TC_API_14. Повтор уникального кода отдела."""
    response = client.post("/api/v1/departments", headers=admin, json=new_department)
    assert response.status_code == 409
    assert response.json()["detail"] == "Запись с такими уникальными данными уже есть"


def test_department_in_use(client, admin, department_id):
    """TC_API_15. Удаление отдела с сотрудником."""
    response = client.delete(f"/api/v1/departments/{department_id}", headers=admin)
    assert response.status_code == 409
    assert response.json()["detail"] == "Запись используется в других данных"


def test_create_employee(client, admin, new_employee):
    """TC_API_16. Создание карточки сотрудника."""
    response = client.post("/api/v1/employees", headers=admin, json=new_employee)
    assert response.status_code == 201
    assert response.json()["email"] == new_employee["email"]
    assert response.json()["department_id"] == new_employee["department_id"]


def test_read_employee(client, head, employee):
    """TC_API_17. Чтение публичных полей сотрудника."""
    response = client.get(f"/api/v1/employees/{employee['id']}", headers=head)
    assert response.status_code == 200
    assert response.json()["id"] == employee["id"]
    assert response.json()["email"] == employee["email"]
    assert "inn" not in response.json()


def test_search_surname(client, head, employee, surname_query):
    """TC_API_18. Поиск по фамилии с опечаткой."""
    response = client.get("/api/v1/employees", headers=head, params={"last_name": surname_query})
    assert response.status_code == 200
    assert response.json() == [employee]


def test_replace_employee(client, admin, employee, replacement_employee):
    """TC_API_19. Полная замена карточки сотрудника."""
    response = client.put(f"/api/v1/employees/{employee['id']}", headers=admin, json=replacement_employee)
    assert response.status_code == 200
    assert response.json()["last_name"] == replacement_employee["last_name"]
    assert response.json()["email"] == replacement_employee["email"]


def test_transfer_employee(client, admin, employee, department):
    """TC_API_20. Перевод сотрудника в другой отдел."""
    response = client.patch(f"/api/v1/employees/{employee['id']}", headers=admin, json={"department_id": department["id"]})
    assert response.status_code == 200
    assert response.json()["department_id"] == department["id"]
    assert response.json()["id"] == employee["id"]


def test_delete_employee(client, admin, employee):
    """TC_API_21. Удаление свободной карточки сотрудника."""
    response = client.delete(f"/api/v1/employees/{employee['id']}", headers=admin)
    assert response.status_code == 204
    assert response.content == b""


def test_invalid_employee(client, admin):
    """TC_API_22. Отклонение пустой карточки."""
    response = client.post("/api/v1/employees", headers=admin, json={})
    assert response.status_code == 422
    assert response.json()["detail"]


def test_create_task(client, head, head_account, new_task):
    """TC_API_23. Постановка задачи и запись автора."""
    response = client.post("/api/v1/tasks", headers=head, json=new_task)
    assert response.status_code == 201
    assert response.json()["title"] == new_task["title"]
    assert response.json()["created_by_id"] == head_account.id


def test_get_task(client, worker, task):
    """TC_API_24. Просмотр своей задачи."""
    response = client.get(f"/api/v1/tasks/{task['id']}", headers=worker)
    assert response.status_code == 200
    assert response.json() == task


def test_replace_task(client, head, task, replacement_task):
    """TC_API_25. Полная замена задачи."""
    response = client.put(f"/api/v1/tasks/{task['id']}", headers=head, json=replacement_task)
    assert response.status_code == 200
    assert response.json()["id"] == task["id"]
    assert response.json()["title"] == replacement_task["title"]


def test_take_task(client, worker, task):
    """TC_API_26. Работник принимает задачу."""
    response = client.patch(f"/api/v1/tasks/{task['id']}", headers=worker, json={"status_code": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status_code"] == "in_progress"


def test_complete_task(client, head, task, head_account):
    """TC_API_27. Руководитель подтверждает выполнение."""
    response = client.patch(f"/api/v1/tasks/{task['id']}", headers=head, json={"status_code": "done"})
    assert response.status_code == 200
    assert response.json()["status_code"] == "done"
    assert response.json()["completed_at"]
    assert response.json()["completed_by_id"] == head_account.id


def test_delete_task(client, head, task):
    """TC_API_28. Удаление задачи руководителем."""
    response = client.delete(f"/api/v1/tasks/{task['id']}", headers=head)
    assert response.status_code == 204
    assert response.content == b""


def test_overdue(client, head, overdue_task, task):
    """TC_API_29. Отбор просроченных задач."""
    response = client.get("/api/v1/tasks", headers=head, params={"overdue": True})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == overdue_task
    assert response.json()[0]["is_overdue"] is True


def test_done_filter(client, director, closed_task, foreign_task):
    """TC_API_30. Отбор выполненных задач."""
    response = client.get("/api/v1/tasks", headers=director, params={"status_code": "done"})
    assert response.status_code == 200
    assert response.json() == [closed_task]
