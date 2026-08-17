"""SQLAlchemy engine and session factory."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.base import Base

logger = get_logger(__name__)
settings = get_settings()

connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables and verify the database connection."""
    # Import models so metadata is registered before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    if settings.is_sqlite:
        dialect = "sqlite"
    elif settings.is_mssql:
        dialect = "mssql"
    else:
        dialect = "other"
    logger.info("Database initialized (%s)", dialect)


def _ensure_sqlite_columns() -> None:
    """Add newly introduced columns on existing SQLite demo DBs."""
    if not settings.is_sqlite:
        return
    with engine.begin() as connection:
        rows = connection.execute(text("PRAGMA table_info(detections)")).fetchall()
        if not rows:
            return
        existing = {row[1] for row in rows}  # column name
        if "vehicle_image_path" not in existing:
            connection.execute(
                text("ALTER TABLE detections ADD COLUMN vehicle_image_path VARCHAR(512)")
            )
            logger.info("Added detections.vehicle_image_path column")

        alert_rows = connection.execute(text("PRAGMA table_info(alerts)")).fetchall()
        if not alert_rows:
            return
        alert_cols = {row[1] for row in alert_rows}
        if "last_seen_at" not in alert_cols:
            connection.execute(text("ALTER TABLE alerts ADD COLUMN last_seen_at DATETIME"))
            logger.info("Added alerts.last_seen_at column")
        if "sighting_count" not in alert_cols:
            connection.execute(
                text("ALTER TABLE alerts ADD COLUMN sighting_count INTEGER DEFAULT 1")
            )
            logger.info("Added alerts.sighting_count column")
