from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import router as auth_router
from app.database import get_session
from app.reports import router as reports_router
from app.routes import router

app = FastAPI(title="АРМ учёта производственных задач", version="1.0.0")
app.include_router(auth_router)
app.include_router(router)
app.include_router(reports_router)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError):
    details = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/api/v1/health")
@app.get("/api/v2/health")
def database_health(session: Session = Depends(get_session)):
    try:
        revision = session.scalar(text("SELECT version_num FROM alembic_version"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="База данных недоступна или не подготовлена")
    if revision != "0002":
        raise HTTPException(status_code=503, detail="Примените миграции: alembic upgrade head")
    return {"status": "ok", "database": "ok"}
