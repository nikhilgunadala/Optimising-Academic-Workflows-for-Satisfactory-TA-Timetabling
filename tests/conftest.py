import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app.db.base import Base
from backend.app.models import *

TEST_DATABASE_URL = "sqlite:///./test_app.db"

test_sync_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=test_sync_engine, autocommit=False, autoflush=False)


@event.listens_for(test_sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture(scope="function", autouse=True)
def clean_database():
    """Ensure every test runs against a completely fresh, isolated database."""
    Base.metadata.drop_all(bind=test_sync_engine)
    Base.metadata.create_all(bind=test_sync_engine)
    yield
    Base.metadata.drop_all(bind=test_sync_engine)


@pytest.fixture(scope="function")
def db_session():
    """Provides an isolated database session for the test."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
