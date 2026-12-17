from datetime import datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Path, Query, Response
from pydantic import BaseModel
from sqlalchemy import and_, func, select

from app.access import check_department
from app.api.controllers.auth import Admin, Database, Manager
from app.models import Department, Employee, Task
from app.services.report_files import report_file

router = APIRouter(prefix="/reports", tags=["Отчёты"])
RecordId = Annotated[int, Path(ge=1, le=9223372036854775807)]
Year = Annotated[int, Query(ge=2000, le=9998)]
Month = Annotated[int, Query(ge=1, le=12)]
Format = Literal["docx", "xlsx"]
REPORT_ZONE = ZoneInfo("Asia/Yekaterinburg")
FILE_RESPONSES = {
    200: {
        "description": "Скачать отчёт",
        "content": {
            f"application/vnd.openxmlformats-officedocument.{kind}": {
                "schema": {"type": "string", "format": "binary"}
            }
            for kind in ("wordprocessingml.document", "spreadsheetml.sheet")
        },
    }
}


class MonthlyProgress(BaseModel):
    month: int
    assigned: int
    completed: int
    percent: float


def period(year: int, month: int | None):
    start = datetime(year, month or 1, 1, tzinfo=REPORT_ZONE)
    end = (
        datetime(year, month + 1, 1, tzinfo=REPORT_ZONE)
        if month and month < 12
        else datetime(year + 1, 1, 1, tzinfo=REPORT_ZONE)
    )
    return start, end


def progress_columns(start, end):
    counted = and_(
        Task.created_at >= start, Task.created_at < end, Task.status_code != "cancelled"
    )
    assigned = func.count(Task.id).filter(counted)
    completed = func.count(Task.id).filter(
        and_(counted, Task.status_code == "done", Task.completed_at < end)
    )
    return assigned, completed


def percentage(assigned: int, completed: int) -> float:
    return round(100 * completed / assigned, 2) if assigned else 0.0


@router.get("/headcount/{format}", responses=FILE_RESPONSES, response_class=Response)
def headcount(format: Format, session: Database, actor: Admin):
    statement = (
        select(Department.code, Department.name, func.count(Employee.id))
        .outerjoin(
            Employee,
            and_(Employee.department_id == Department.id, Employee.is_active.is_(True)),
        )
        .group_by(Department.id)
        .order_by(Department.code)
    )
    rows = [tuple(row) for row in session.execute(statement)]
    rows.append(("", "Всего по предприятию", sum(row[2] for row in rows)))
    return report_file(
        format,
        "headcount",
        "Численность действующих сотрудников",
        ("Код", "Подразделение", "Численность"),
        rows,
    )


@router.get(
    "/departments/{record_id}/tasks/{format}",
    responses=FILE_RESPONSES,
    response_class=Response,
)
def department_tasks(
    record_id: RecordId,
    format: Format,
    session: Database,
    actor: Manager,
    year: Year,
    month: Month | None = None,
):
    check_department(actor, record_id)
    department = session.get(Department, record_id)
    if department is None:
        raise HTTPException(404, "Подразделение не найдено")
    start, end = period(year, month)
    assigned, completed = progress_columns(start, end)
    statement = (
        select(Employee, assigned, completed)
        .outerjoin(
            Task, and_(Task.assignee_id == Employee.id, Task.department_id == record_id)
        )
        .where(Employee.department_id == record_id)
        .group_by(Employee.id)
        .order_by(Employee.last_name, Employee.first_name, Employee.id)
    )
    rows = []
    for employee, task_count, done_count in session.execute(statement):
        name = " ".join(
            filter(
                None, (employee.last_name, employee.first_name, employee.middle_name)
            )
        )
        rows.append((name, task_count, done_count, percentage(task_count, done_count)))
    label = str(year) if month is None else f"{month:02d}.{year}"
    return report_file(
        format,
        "task-completion",
        f"Выполнение задач. {department.name}. {label}",
        ("Сотрудник", "Назначено", "Выполнено", "Процент"),
        rows,
    )


def monthly_progress(record_id, session, actor, year):
    employee = session.get(Employee, record_id)
    if employee is None or (
        actor.role_code == "department_head"
        and employee.department_id != actor.employee.department_id
    ):
        raise HTTPException(404, "Сотрудник не найден")
    columns = [
        column
        for month in range(1, 13)
        for column in progress_columns(*period(year, month))
    ]
    start, end = period(year, None)
    statement = select(*columns).where(
        Task.assignee_id == record_id,
        Task.created_at >= start,
        Task.created_at < end,
    )
    if actor.role_code == "department_head":
        statement = statement.where(Task.department_id == employee.department_id)
    counts = session.execute(statement).one()
    return [
        MonthlyProgress(
            month=month,
            assigned=assigned,
            completed=completed,
            percent=percentage(assigned, completed),
        )
        for month, (assigned, completed) in enumerate(
            zip(counts[::2], counts[1::2]), start=1
        )
    ]


@router.get("/employees/{record_id}/progress", response_model=list[MonthlyProgress])
def employee_progress(
    record_id: RecordId, session: Database, actor: Manager, year: Year
):
    return monthly_progress(record_id, session, actor, year)


@router.get(
    "/employees/{record_id}/progress.xlsx",
    responses=FILE_RESPONSES,
    response_class=Response,
)
def employee_progress_chart(
    record_id: RecordId, session: Database, actor: Manager, year: Year
):
    rows = [
        (item.month, item.assigned, item.completed, item.percent)
        for item in monthly_progress(record_id, session, actor, year)
    ]
    return report_file(
        "xlsx",
        "employee-progress",
        f"Сотрудник № {record_id}. Выполнение за {year} год",
        ("Месяц", "Назначено", "Выполнено", "Процент"),
        rows,
        progress_chart=True,
    )
