from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.access import limit_scope


def get_record(session, model, record_id, actor, lock=False):
    statement = limit_scope(select(model).where(model.id == record_id), model, actor)
    if lock:
        statement = statement.with_for_update()
    record = session.scalar(statement)
    if record is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    return record


def require_reference(session, model, record_id, field):
    if record_id is not None and session.get(model, record_id) is None:
        raise HTTPException(
            status_code=422, detail=f"{field}: связанная запись не найдена"
        )


def save(session, record=None, deleting=False):
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        code = getattr(error.orig, "sqlstate", None)
        if code == "23505":
            raise HTTPException(
                status_code=409, detail="Запись с такими уникальными данными уже есть"
            ) from None
        if code == "23503":
            if deleting:
                raise HTTPException(
                    status_code=409, detail="Запись используется в других данных"
                ) from None
            raise HTTPException(
                status_code=422, detail="Связанная запись не найдена"
            ) from None
        raise HTTPException(
            status_code=422, detail="Данные нарушают ограничения базы"
        ) from None
    if record is not None:
        session.refresh(record)
    return record
