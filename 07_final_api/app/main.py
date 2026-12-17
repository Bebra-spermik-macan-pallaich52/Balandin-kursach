from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import v1, v2
from app.api.documentation import install_docs
from app.database import get_session
from app.errors import validation_error

app = FastAPI(
    title="АРМ учёта производственных задач",
    version="2.0.0",
    docs_url=None,
    redoc_url=None,
)
app.add_exception_handler(RequestValidationError, validation_error)
app.include_router(v1.router, prefix="/api/v1")
app.include_router(v2.router, prefix="/api/v2")
install_docs(app)


@app.get("/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/api/v1/health")
@app.get("/api/v2/health")
def database_health(session: Session = Depends(get_session)):
    try:
        revision = session.scalar(text("SELECT version_num FROM alembic_version"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="База данных недоступна или не подготовлена"
        )
    if revision != "0002":
        raise HTTPException(
            status_code=503, detail="Примените миграции: alembic upgrade head"
        )
    return {"status": "ok", "database": "ok"}
