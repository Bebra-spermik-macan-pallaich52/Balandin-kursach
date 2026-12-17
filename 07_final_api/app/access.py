from fastapi import HTTPException

from app.models import Department, Task, User


def limit_scope(statement, model, actor: User):
    if actor.role_code == "department_head":
        department = model.id if model is Department else model.department_id
        return statement.where(department == actor.employee.department_id)
    if actor.role_code == "employee":
        if model is Task:
            return statement.where(Task.assignee_id == actor.employee_id)
        raise HTTPException(403, "Недостаточно прав")
    return statement


def check_department(actor: User, department_id: int) -> None:
    if (
        actor.role_code == "department_head"
        and department_id != actor.employee.department_id
    ):
        raise HTTPException(403, "Недоступное подразделение")
