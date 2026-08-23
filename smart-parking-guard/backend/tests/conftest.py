"""Pytest fixtures for Phase 1."""

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure test env is set before app imports settings.
os.environ.setdefault("APP_ENV", "test")
# In-memory DB for isolated unit tests only (not used in production).
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production")
os.environ["ADMIN_EMAIL"] = "admin@smartparking.guard"
os.environ["ADMIN_PASSWORD"] = "admin123"
os.environ["ADMIN_NAME"] = "Security Admin"
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ["LIVE_MONITORING_ENABLED"] = "false"
os.environ["LIVE_MONITORING_ALWAYS"] = "false"

from app.core.config import get_settings
from app.core.runtime_settings import get_runtime_settings
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app import models  # noqa: F401  — register ORM metadata for create_all
from app.services.user_service import UserService

get_settings.cache_clear()
get_runtime_settings().reset_from_env()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """In-memory SQLite session for isolated tests."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    UserService(session).seed_default_admin()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """HTTP test client with overridden DB dependency."""

    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
