from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import get_database_url

engine = create_engine(get_database_url(), pool_pre_ping=True, hide_parameters=True)


def get_session():
    with Session(engine, expire_on_commit=False) as session:
        yield session
