from io import BytesIO

from docx import Document
from openpyxl import load_workbook


def test_own_tasks(client, worker, task, foreign_task):
    """TC_API_31. Видимость только назначенных задач."""
    response = client.get("/api/v1/tasks", headers=worker)
    assert response.status_code == 200
    assert response.json() == [task]


def test_foreign_department(client, head, foreign_task):
    """TC_API_32. Чтение задачи чужого отдела."""
    response = client.get(f"/api/v1/tasks/{foreign_task['id']}", headers=head)
    assert response.status_code == 404
    assert response.json()["detail"] == "Запись не найдена"


def test_worker_cannot_complete(client, worker, task):
    """TC_API_33. Запрет подтверждения работником."""
    response = client.patch(f"/api/v1/tasks/{task['id']}", headers=worker, json={"status_code": "done"})
    assert response.status_code == 403
    assert "detail" in response.json()


def test_spoof_author(client, head, new_task, worker_account):
    """TC_API_34. Отказ при подмене постановщика."""
    response = client.post("/api/v1/tasks", headers=head, json=new_task | {"created_by_id": worker_account.id})
    assert response.status_code == 422
    assert "учётной записью" in response.json()["detail"]


def test_assign_outside(client, admin, foreign_task, worker_account):
    """TC_API_35. Отказ при назначении работника чужого отдела."""
    response = client.patch(f"/api/v1/tasks/{foreign_task['id']}", headers=admin, json={"assignee_id": worker_account.employee_id})
    assert response.status_code == 422
    assert "подразделения" in response.json()["detail"]


def test_write_private(client, admin, employee, details):
    """TC_API_36. Заполнение кадровой карточки."""
    response = client.put(f"/api/v1/employees/{employee['id']}/personal-data", headers=admin, json=details)
    assert response.status_code == 200
    assert response.json()["inn"] == details["inn"]
    assert response.json()["snils"] == details["snils"]


def test_read_private_admin(client, admin, private_path, details):
    """TC_API_37. Чтение кадровой карточки администратором."""
    response = client.get(f"{private_path}", headers=admin)
    assert response.status_code == 200
    assert response.json()["passport_number"] == details["passport_number"]


def test_read_private_head(client, head, private_path, details):
    """TC_API_38. Чтение кадровой карточки руководителем отдела."""
    response = client.get(f"{private_path}", headers=head)
    assert response.status_code == 403
    assert response.json()["detail"] == "Недостаточно прав"


def test_headcount(client, admin):
    """TC_API_39. Численность в Excel."""
    response = client.get("/api/v1/reports/headcount/xlsx", headers=admin)
    assert response.status_code == 200
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet["B4"].value == "Всего по предприятию"
    assert sheet["C4"].value == 1


def test_headcount_forbidden(client, worker):
    """TC_API_40. Запрет выгрузки численности работнику."""
    response = client.get("/api/v1/reports/headcount/docx", headers=worker)
    assert response.status_code == 403
    assert response.json()["detail"] == "Недостаточно прав"


def test_word_report(client, head, department_id, report_date):
    """TC_API_41. Месячный отчёт отдела в Word."""
    response = client.get(f"/api/v1/reports/departments/{department_id}/tasks/docx", headers=head, params={"year": report_date.year, "month": report_date.month})
    assert response.status_code == 200
    table = Document(BytesIO(response.content)).tables[0]
    assert table.cell(0, 0).text == "Сотрудник"
    assert len(table.rows) == 3


def test_annual_report(client, head, department_id, report_date):
    """TC_API_42. Годовой отчёт отдела в Excel."""
    response = client.get(f"/api/v1/reports/departments/{department_id}/tasks/xlsx", headers=head, params={"year": report_date.year})
    assert response.status_code == 200
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet["D2"].value == "Процент"
    assert sheet.max_row == 4


def test_progress(client, head, report_date, worker_account):
    """TC_API_43. Помесячный процент выполнения."""
    response = client.get(f"/api/v1/reports/employees/{worker_account.employee_id}/progress", headers=head, params={"year": report_date.year})
    assert response.status_code == 200
    assert len(response.json()) == 12
    assert response.json()[report_date.month - 1] == {
        "month": report_date.month, "assigned": 2, "completed": 1, "percent": 50.0,
    }


def test_chart(client, head, report_date, worker_account):
    """TC_API_44. Диаграмма по сотруднику в Excel."""
    response = client.get(f"/api/v1/reports/employees/{worker_account.employee_id}/progress.xlsx", headers=head, params={"year": report_date.year})
    assert response.status_code == 200
    sheet = load_workbook(BytesIO(response.content)).active
    assert len(sheet._charts) == 1
    assert sheet.max_row == 14


def test_deny_foreign_report(client, head, department, report_date):
    """TC_API_45. Отчёт руководителя по чужому отделу."""
    response = client.get(f"/api/v1/reports/departments/{department['id']}/tasks/xlsx", headers=head, params={"year": report_date.year})
    assert response.status_code == 403
    assert "detail" in response.json()


def test_retired_token(client, disabled_worker):
    """TC_API_46. Блокировка ранее выданного токена."""
    response = client.get("/api/v1/auth/me", headers=disabled_worker)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_page(client, admin):
    """TC_API_47. Ограничение размера страницы."""
    response = client.get("/api/v1/tasks", headers=admin, params={"limit": 0})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "limit"]


def test_foreign_update(client, worker, foreign_task):
    """TC_API_48. Отказ при изменении чужой задачи."""
    response = client.patch(f"/api/v1/tasks/{foreign_task['id']}", headers=worker, json={"status_code": "in_progress"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Запись не найдена"


def test_invalid_task(client, head):
    """TC_API_49. Обязательные поля задачи."""
    response = client.post("/api/v1/tasks", headers=head, json={})
    assert response.status_code == 422
    assert response.json()["detail"]


def test_missing_task(client, head, deleted_task):
    """TC_API_50. Чтение удалённой задачи."""
    response = client.get(f"/api/v1/tasks/{deleted_task}", headers=head)
    assert response.status_code == 404
    assert response.json()["detail"] == "Запись не найдена"


def test_reopen(client, head, closed_task):
    """TC_API_51. Повторное открытие выполненной задачи."""
    response = client.patch(f"/api/v1/tasks/{closed_task['id']}", headers=head, json={"status_code": "in_progress"})
    assert response.status_code == 200
    assert response.json()["completed_at"] is None
    assert response.json()["completed_by_id"] is None


def test_private_fields_hidden(client, admin, private_path, employee):
    """TC_API_52. Конфиденциальность обычной карточки."""
    response = client.get(f"/api/v1/employees/{employee['id']}", headers=admin)
    assert response.status_code == 200
    assert "passport_number" not in response.json()
    assert "inn" not in response.json()
    assert "snils" not in response.json()
