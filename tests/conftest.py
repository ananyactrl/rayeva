"""
Shared test fixtures — single test database for all modules.
"""

import os
os.environ.setdefault("GEMINI_API_KEY", "test-dummy-key")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base
from database.connection import get_db
from main import app

# ── Single in-memory test database ──────────────────────────────────

TEST_ENGINE = create_engine(
    "sqlite:///./test_rayeva.db",
    connect_args={"check_same_thread": False},
)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


def _override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture(autouse=True)
def setup_test_db():
    """Create all tables before each test, drop after."""
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)
