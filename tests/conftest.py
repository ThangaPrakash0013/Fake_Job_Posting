"""
Shared pytest fixtures.

Adds backend/ to sys.path so tests can `import app...`, and provides a
FastAPI TestClient wired to an isolated in-memory SQLite database (so tests
never touch the real dev/production database).
"""
import os
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(REPO_ROOT, "backend")
sys.path.insert(0, BACKEND_DIR)

# Point ML_ARTIFACTS_DIR at the real trained artifacts before any app import
os.environ.setdefault("ML_ARTIFACTS_DIR", os.path.join(BACKEND_DIR, "app", "ml", "artifacts"))
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return engine


@pytest.fixture(scope="session")
def client(test_engine):
    from app.database.session import Base, get_db
    from app.main import app
    from app.ml.inference import load_engine

    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Load the real trained model artifacts once for the whole test session
    load_engine()

    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c
