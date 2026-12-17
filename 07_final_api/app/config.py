import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.local")
load_dotenv(ROOT / ".env")


def get_database_url(name="DATABASE_URL"):
    url = os.environ[name]
    if make_url(url).drivername != "postgresql+psycopg":
        raise ValueError("Используйте PostgreSQL: postgresql+psycopg://...")
    return url
