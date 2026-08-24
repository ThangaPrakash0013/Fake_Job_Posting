"""
Database session management.

Uses PostgreSQL in production (via DATABASE_URL, set in docker-compose /
.env). Falls back to a local SQLite file when no PostgreSQL is configured,
so the API can be run and tested without Docker.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency that yields a database session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables if they don't already exist.

    NOTE: for a portfolio/production-style project at this scope we create
    tables directly from the ORM metadata rather than wiring up Alembic
    migrations, to keep the deployment footprint small. In a larger system
    this would be replaced with versioned Alembic migrations.
    """
    from app.models import job_posting  # noqa: F401  (ensures models are registered)
    Base.metadata.create_all(bind=engine)
