"""
Database connection management.

• `engine`   — SQLAlchemy engine (created once)
• `get_db()` — FastAPI dependency that yields a session per request
• `init_db()`— Creates all tables on startup
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import get_settings

_settings = get_settings()

engine = create_engine(
    _settings.database_url,
    connect_args={"check_same_thread": False},  # required for SQLite
    echo=_settings.app_debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency — one session per request, auto-closed."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create tables that don't yet exist (safe to call repeatedly)."""
    from database.models import Base  # noqa: F811 – deferred import avoids cycles

    Base.metadata.create_all(bind=engine)
